#!/usr/bin/env python3
"""
Script d'indexation du dataset NASA Astéroïdes pour le TP Découverte
Module ELK - Elasticsearch 9.4.2
Dataset : dataset.csv (~1 million de lignes)

Usage:
  python3 tp-asteroids-dataset.py                  # Crée l'index + mapping seulement
  python3 tp-asteroids-dataset.py --index           # Crée l'index + mapping + indexe les données
  python3 tp-asteroids-dataset.py --index --reset   # Supprime l'index existant et réindexe
"""

import csv
import json
import argparse
import sys
import time
import requests
from pathlib import Path

# ── Configuration ────────────────────────────────────────────────────────────
ELASTICSEARCH_URL = "http://localhost:9200"
INDEX_NAME = "asteroids"
CSV_FILE = "dataset.csv"
BATCH_SIZE = 2000          # Documents par batch bulk (optimisé pour 1M docs)
REFRESH_INTERVAL_INDEXING = "-1"   # Désactivé pendant l'indexation (perf)
REFRESH_INTERVAL_NORMAL   = "1s"

# ── Mapping explicite ─────────────────────────────────────────────────────────
# Justifications :
#   - keyword pour les champs d'agrégation/filtrage exact (class, neo, pha via bool)
#   - text+keyword (multi-field) pour full_name/name : recherche + agrégation
#   - double pour les paramètres orbitaux (haute précision requise)
#   - float pour diameter, albedo, H (précision suffisante, moins de stockage)
#   - dynamic: false -> on refuse les champs inconnus pour éviter le mapping explosion
MAPPING = {
    "settings": {
        "number_of_shards": 3,
        "number_of_replicas": 1,
        "refresh_interval": REFRESH_INTERVAL_NORMAL
    },
    "mappings": {
        "dynamic": "false",
        "properties": {
            # Identifiants
            "id":        {"type": "keyword"},
            "spkid":     {"type": "keyword"},
            "pdes":      {"type": "keyword"},
            "prefix":    {"type": "keyword"},

            # Noms (multi-field : full-text + agrégation)
            "full_name": {
                "type": "text",
                "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}
            },
            "name": {
                "type": "text",
                "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}
            },

            # Booléens (Y/N dans le CSV)
            "neo": {"type": "boolean"},
            "pha": {"type": "boolean"},

            # Caractéristiques physiques
            "H":                {"type": "float"},
            "diameter":         {"type": "float"},
            "albedo":           {"type": "float"},
            "diameter_sigma":   {"type": "float"},

            # Orbite et classification
            "orbit_id":  {"type": "keyword"},
            "equinox":   {"type": "keyword"},
            "class":     {"type": "keyword"},
            "rms":       {"type": "float"},

            # Epochs
            "epoch":     {"type": "double"},
            "epoch_mjd": {"type": "double"},
            "epoch_cal": {"type": "keyword"},  # format YYYYMMDD.xxx → keyword

            # Paramètres orbitaux (double pour haute précision)
            "e":   {"type": "double"},
            "a":   {"type": "double"},
            "q":   {"type": "double"},
            "i":   {"type": "double"},
            "om":  {"type": "double"},
            "w":   {"type": "double"},
            "ma":  {"type": "double"},
            "ad":  {"type": "double"},
            "n":   {"type": "double"},
            "tp":  {"type": "double"},
            "tp_cal": {"type": "keyword"},
            "per":    {"type": "double"},
            "per_y":  {"type": "double"},
            "moid":   {"type": "double"},
            "moid_ld":{"type": "double"},

            # Incertitudes orbitales (sigma_*)
            "sigma_e":  {"type": "double"},
            "sigma_a":  {"type": "double"},
            "sigma_q":  {"type": "double"},
            "sigma_i":  {"type": "double"},
            "sigma_om": {"type": "double"},
            "sigma_w":  {"type": "double"},
            "sigma_ma": {"type": "double"},
            "sigma_ad": {"type": "double"},
            "sigma_n":  {"type": "double"},
            "sigma_tp": {"type": "double"},
            "sigma_per":{"type": "double"}
        }
    }
}


def check_connection():
    """Vérifie que le cluster ES est disponible."""
    try:
        r = requests.get(f"{ELASTICSEARCH_URL}/_cluster/health", timeout=10)
        health = r.json()
        status = health.get("status", "unknown")
        nodes  = health.get("number_of_nodes", 0)
        print(f"✅ Cluster ES OK — status: {status}, nœuds: {nodes}")
        return True
    except Exception as e:
        print(f"❌ Impossible de joindre Elasticsearch: {e}")
        print(f"   → Vérifier que les conteneurs sont démarrés : docker-compose up -d")
        return False


def delete_index():
    """Supprime l'index s'il existe déjà."""
    r = requests.delete(f"{ELASTICSEARCH_URL}/{INDEX_NAME}")
    if r.status_code in (200, 404):
        print(f"🗑️  Index '{INDEX_NAME}' supprimé (ou inexistant)")
    else:
        print(f"⚠️  Suppression : {r.status_code} — {r.text[:200]}")


def create_index():
    """Crée l'index avec le mapping explicite."""
    r = requests.put(
        f"{ELASTICSEARCH_URL}/{INDEX_NAME}",
        headers={"Content-Type": "application/json"},
        json=MAPPING
    )
    if r.status_code in (200, 201):
        print(f"✅ Index '{INDEX_NAME}' créé avec mapping (3 shards, 1 replica)")
    else:
        print(f"❌ Erreur création index: {r.status_code} — {r.text[:300]}")
        sys.exit(1)


def parse_bool(value):
    """Convertit Y/N/y/n/true/false en booléen Python."""
    if isinstance(value, bool):
        return value
    v = str(value).strip().lower()
    if v in ("y", "yes", "true", "1"):
        return True
    if v in ("n", "no", "false", "0"):
        return False
    return None  # valeur manquante → None = non indexé


def parse_float(value):
    """Convertit en float, retourne None si vide ou invalide."""
    v = str(value).strip()
    if not v:
        return None
    try:
        return float(v)
    except ValueError:
        return None


def parse_double(value):
    """Identique à parse_float mais sémantiquement pour les doubles."""
    return parse_float(value)


def clean_document(row, headers):
    """
    Transforme une ligne CSV brute en document Elasticsearch propre.
    - Supprime les champs vides (None)
    - Convertit les types
    """
    doc = {}

    BOOL_FIELDS   = {"neo", "pha"}
    FLOAT_FIELDS  = {"H", "diameter", "albedo", "diameter_sigma", "rms"}
    DOUBLE_FIELDS = {
        "epoch", "epoch_mjd",
        "e", "a", "q", "i", "om", "w", "ma", "ad", "n", "tp", "per", "per_y",
        "moid", "moid_ld",
        "sigma_e", "sigma_a", "sigma_q", "sigma_i", "sigma_om", "sigma_w",
        "sigma_ma", "sigma_ad", "sigma_n", "sigma_tp", "sigma_per"
    }
    KEYWORD_FIELDS = {
        "id", "spkid", "pdes", "prefix", "orbit_id", "equinox", "class",
        "epoch_cal", "tp_cal"
    }
    TEXT_FIELDS = {"full_name", "name"}

    for header in headers:
        raw = row.get(header, "").strip()

        if header in BOOL_FIELDS:
            val = parse_bool(raw)
        elif header in FLOAT_FIELDS:
            val = parse_float(raw)
        elif header in DOUBLE_FIELDS:
            val = parse_double(raw)
        else:
            val = raw if raw else None  # keyword/text : None si vide

        if val is not None:
            doc[header] = val

    return doc


def set_refresh_interval(interval):
    """Modifie le refresh_interval de l'index (optimisation indexation)."""
    r = requests.put(
        f"{ELASTICSEARCH_URL}/{INDEX_NAME}/_settings",
        headers={"Content-Type": "application/json"},
        json={"index": {"refresh_interval": interval}}
    )
    if r.status_code == 200:
        print(f"⚙️  refresh_interval → {interval}")


def index_csv():
    """Lit le CSV et indexe par batches via l'API Bulk."""
    csv_path = Path(CSV_FILE)
    if not csv_path.exists():
        print(f"❌ Fichier '{CSV_FILE}' introuvable.")
        print(f"   → Place dataset.csv dans le même répertoire que ce script.")
        sys.exit(1)

    print(f"\n🔄 Lecture de {CSV_FILE}...")

    # Optimisation : désactiver le refresh pendant l'indexation
    set_refresh_interval(REFRESH_INTERVAL_INDEXING)

    total_indexed = 0
    total_errors  = 0
    batch_count   = 0
    start_time    = time.time()

    with open(csv_path, encoding="utf-8", newline="") as csvfile:
        reader = csv.DictReader(csvfile)
        headers = reader.fieldnames
        print(f"📋 Colonnes détectées : {len(headers)} — {headers[:5]}...")

        batch = []

        for row in reader:
            doc = clean_document(row, headers)
            doc_id = doc.get("id") or doc.get("spkid")

            # Format bulk : action + document
            action = {"index": {"_index": INDEX_NAME}}
            if doc_id:
                action["index"]["_id"] = doc_id

            batch.append(json.dumps(action))
            batch.append(json.dumps(doc))

            if len(batch) >= BATCH_SIZE * 2:
                errors = send_bulk(batch)
                total_indexed += BATCH_SIZE
                total_errors  += errors
                batch_count   += 1
                batch = []

                if batch_count % 50 == 0:
                    elapsed = time.time() - start_time
                    docs_per_sec = total_indexed / elapsed if elapsed > 0 else 0
                    print(f"   ✅ {total_indexed:,} docs indexés — {docs_per_sec:.0f} docs/s — {total_errors} erreurs")

        # Dernier batch
        if batch:
            remainder = len(batch) // 2
            errors = send_bulk(batch)
            total_indexed += remainder
            total_errors  += errors

    # Réactiver le refresh
    set_refresh_interval(REFRESH_INTERVAL_NORMAL)

    # Force refresh final
    requests.post(f"{ELASTICSEARCH_URL}/{INDEX_NAME}/_refresh")

    elapsed = time.time() - start_time
    print(f"\n✅ Indexation terminée en {elapsed:.1f}s")
    print(f"   Documentés indexés : {total_indexed:,}")
    print(f"   Erreurs            : {total_errors}")

    # Vérification count
    try:
        r = requests.get(f"{ELASTICSEARCH_URL}/{INDEX_NAME}/_count")
        count = r.json().get("count", 0)
        print(f"📊 Documents dans l'index : {count:,}")
    except Exception:
        pass


def send_bulk(batch):
    """Envoie un batch bulk, retourne le nombre d'erreurs."""
    payload = "\n".join(batch) + "\n"
    try:
        r = requests.post(
            f"{ELASTICSEARCH_URL}/_bulk",
            headers={"Content-Type": "application/x-ndjson"},
            data=payload.encode("utf-8"),
            timeout=60
        )
        r.raise_for_status()
        result = r.json()
        if result.get("errors"):
            return sum(
                1 for item in result.get("items", [])
                if "error" in item.get("index", {})
            )
        return 0
    except Exception as e:
        print(f"   ⚠️  Erreur bulk: {e}")
        return len(batch) // 2


def print_index_info():
    """Affiche les infos de l'index après création/indexation."""
    try:
        r = requests.get(f"{ELASTICSEARCH_URL}/_cat/indices/{INDEX_NAME}?v&h=health,status,index,pri,rep,docs.count,store.size")
        print(f"\n📊 État de l'index :\n{r.text}")

        r2 = requests.get(f"{ELASTICSEARCH_URL}/_cat/shards/{INDEX_NAME}?v&h=index,shard,prirep,state,node")
        print(f"🔀 Répartition des shards :\n{r2.text}")
    except Exception:
        pass


def main():
    parser = argparse.ArgumentParser(description="Indexation dataset NASA Astéroïdes")
    parser.add_argument("--index", action="store_true", help="Indexe les données dans Elasticsearch")
    parser.add_argument("--reset", action="store_true", help="Supprime l'index existant avant de recréer")
    args = parser.parse_args()

    print("=" * 60)
    print("  TP Découverte - Dataset NASA Astéroïdes")
    print("  Elasticsearch 9.4.2 — Cluster 3 nœuds")
    print("=" * 60)
    print()

    if not check_connection():
        sys.exit(1)

    if args.reset:
        delete_index()

    create_index()

    if args.index:
        index_csv()

    print_index_info()

    print()
    print("=" * 60)
    print("✅ Terminé !")
    print()
    print("Prochaines étapes :")
    if not args.index:
        print("  1. Indexer les données :")
        print("     python3 tp-asteroids-dataset.py --index")
    else:
        print("  1. Ouvrir Kibana : http://localhost:5601")
        print("  2. Créer l'index pattern 'asteroids'")
        print("  3. Lancer les requêtes dans Dev Tools")
    print("=" * 60)


if __name__ == "__main__":
    main()

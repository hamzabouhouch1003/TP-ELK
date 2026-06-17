# Rapport TP Découverte — Astéroïdes NASA
**Module ELK — Elastic Stack 9.4.2**
**Étudiant : Hamza Bouhouch — ISITECH**
**Date : 17 juin 2026**

---

## 1. Contexte et objectifs

Ce TP de découverte porte sur l'exploration et l'analyse d'un dataset NASA contenant **958 524 astéroïdes** référencés. L'objectif est de démontrer la maîtrise complète du module ELK : indexation, mapping, requêtes et visualisations Kibana.

**Stack technique :**
- Elasticsearch 9.4.2 — cluster 3 nœuds
- Kibana 9.4.2
- Python 3.x (script d'ingestion)
- Docker Desktop (Windows)
- Dataset : `dataset.csv` — 958 524 documents, 39 colonnes

---

## 2. Architecture cluster

Le cluster est composé de 3 nœuds Elasticsearch avec une configuration optimisée pour les contraintes RAM :

| Nœud | Rôle | Heap JVM | Port |
|------|------|----------|------|
| es01 | master + data + ingest | 512 MB | 9200 |
| es02 | data + ingest | 512 MB | 9201 |
| es03 | data + ingest | 512 MB | 9202 |

**Justification du heap 512 MB** : la machine hôte dispose d'environ 10-12 GB de RAM partagée avec Docker Desktop et le système. Un heap de 2 GB par nœud (6 GB total) provoquait des OOM kills (exit code 137). La réduction à 512 MB par nœud (1.5 GB total) garantit la stabilité du cluster.

**Vérification cluster :**
```json
GET /_cluster/health
// Résultat : status "green", number_of_nodes: 3
```

---

## 3. Phase 1 — Exploration des données

### 3.1 Structure du dataset

Le fichier `dataset.csv` contient 39 colonnes couvrant :

- **Identifiants** : `id`, `spkid`, `full_name`, `pdes`, `name`, `prefix`
- **Caractéristiques de danger** : `neo` (Near-Earth Object), `pha` (Potentially Hazardous Asteroid)
- **Caractéristiques physiques** : `H` (magnitude absolue), `diameter` (km), `albedo`, `diameter_sigma`
- **Paramètres orbitaux** : `e`, `a`, `q`, `i`, `om`, `w`, `ma`, `ad`, `n`, `tp`, `per`, `per_y`, `moid`, `moid_ld`
- **Incertitudes** : 11 champs `sigma_*`
- **Classification** : `class`, `orbit_id`, `equinox`, `rms`

### 3.2 Champs clés métier

- `neo` : objet dont l'orbite s'approche de celle de la Terre (MOID < 1.3 UA)
- `pha` : sous-ensemble des NEO avec MOID < 0.05 UA **et** diamètre estimé > 140 m — potentiellement dangereux
- `H` : magnitude absolue — plus H est petit, plus l'astéroïde est grand/brillant
- `class` : classification orbitale (MBA = Main Belt, APO = Apollo, AMO = Amor, ATE = Aten, etc.)
- `moid` : distance minimale d'intersection avec l'orbite terrestre (en UA)

---

## 4. Phase 2 — Mapping Elasticsearch

### 4.1 Choix de conception

**`dynamic: false`** : avec 958 524 documents et 39 champs, il est impératif de contrôler le mapping. Cette option refuse tout champ non déclaré, évitant le *mapping explosion* et garantissant la cohérence des types.

**3 shards / 1 replica** : cohérent avec un cluster 3 nœuds — chaque nœud héberge 1 shard primaire et 1 shard replica d'un autre nœud. Total : 6 shards actifs.

### 4.2 Justification des types

| Champ(s) | Type ES | Justification |
|----------|---------|---------------|
| `id`, `spkid`, `pdes`, `orbit_id`, `class` | `keyword` | Identifiants et catégories — recherche exacte et agrégations |
| `full_name`, `name` | `text` + `keyword` (multi-field) | Recherche full-text ET agrégation/tri sur `.keyword` |
| `neo`, `pha` | `boolean` | Valeurs Y/N converties en true/false — filtrage booléen natif |
| `H`, `diameter`, `albedo`, `rms` | `float` | Précision sur 32 bits suffisante, économise le stockage |
| `e`, `a`, `q`, `i`, `om`, `w`, `ma`, `ad`, `n`, `tp`, `per`, `per_y`, `moid`, `moid_ld` | `double` | Paramètres orbitaux nécessitent une haute précision (10+ décimales) |
| `sigma_*` (11 champs) | `double` | Incertitudes très faibles (ex: 4.819E-12) — double obligatoire |
| `epoch_cal`, `tp_cal` | `keyword` | Format YYYYMMDD.xxx — pas de calcul temporel, stockage brut |

### 4.3 Mapping complet (extrait)

```json
PUT /asteroids
{
  "settings": {
    "number_of_shards": 3,
    "number_of_replicas": 1
  },
  "mappings": {
    "dynamic": "false",
    "properties": {
      "id":        { "type": "keyword" },
      "full_name": { "type": "text", "fields": { "keyword": { "type": "keyword" } } },
      "neo":       { "type": "boolean" },
      "pha":       { "type": "boolean" },
      "H":         { "type": "float" },
      "diameter":  { "type": "float" },
      "e":         { "type": "double" },
      "class":     { "type": "keyword" }
    }
  }
}
```

---

## 5. Phase 3 — Stratégie d'indexation

### 5.1 Optimisations appliquées

**Désactivation du refresh pendant l'indexation :**
```json
PUT asteroids/_settings
{ "index": { "refresh_interval": "-1" } }
```
Le refresh toutes les secondes consomme des ressources inutilement pendant l'ingestion massive. Désactivé pendant l'indexation, réactivé à `1s` après.

**Batch size de 2000 documents** : équilibre entre la mémoire heap (512 MB) et le débit. Des batches trop grands provoqueraient des rejections de l'API Bulk.

**Conversion des types à l'ingestion (Python) :**
- `Y/N` → `True/False` Python → booléen ES
- Champs vides → `None` → non indexés (pas de `null` polluting)
- Chaînes numériques → `float()` / `int()`

### 5.2 Résultats

```
Documents indexés  : 958 524
Erreurs            : 0
Taille index       : 881.9 MB (primaires) / 1.72 GB (avec réplicas)
Shards actifs      : 3 primaires + 3 réplicas = 6
Temps d'indexation : 47 987 ms (~48 secondes)
Segments Lucene    : 3 (1 par shard)
```

### 5.3 Vérification

```json
GET asteroids/_count
// { "count": 958524, "_shards": { "total": 3, "successful": 3, "failed": 0 } }
```

---

## 6. Phase 4 — Requêtes

### 6.1 Requêtes simples

**Recherche par nom exact (term)**
```json
GET asteroids/_search
{
  "query": { "term": { "name.keyword": "Ceres" } }
}
// Résultat : 1 Ceres, diameter 939.4 km, class MBA
```

**Tous les NEO**
```json
GET asteroids/_search
{
  "query": { "term": { "neo": true } },
  "size": 5
}
```

**Tous les PHA**
```json
GET asteroids/_search
{
  "query": { "term": { "pha": true } },
  "size": 5
}
// Résultat : 2066 PHA dont Icarus, Apollo, Midas, Adonis
```

**Full-text sur le nom**
```json
GET asteroids/_search
{
  "query": { "match": { "full_name": "Hygiea" } }
}
```

**Filtrer par classe MBA**
```json
GET asteroids/_search
{
  "query": { "term": { "class": "MBA" } },
  "size": 5
}
```

### 6.2 Requêtes numériques (range)

**Astéroïdes de plus de 100 km de diamètre**
```json
GET asteroids/_search
{
  "query": { "range": { "diameter": { "gte": 100 } } },
  "sort": [{ "diameter": "desc" }],
  "size": 10
}
// Résultat : Ceres (939.4 km), Vesta (525.4 km), Pallas (545 km)...
```

**PHA avec diamètre > 1 km (dangereux ET grands)**
```json
GET asteroids/_search
{
  "query": {
    "bool": {
      "must": [
        { "term": { "pha": true } },
        { "range": { "diameter": { "gte": 1 } } }
      ]
    }
  },
  "size": 10
}
```

### 6.3 Agrégations statistiques

**Distribution des classes d'astéroïdes**
```json
GET asteroids/_search
{
  "size": 0,
  "aggs": {
    "par_classe": {
      "terms": { "field": "class", "size": 20 }
    }
  }
}
// Résultat : MBA 89.3%, IMB 2.12%, MCA 1.95%, APO 1.32%...
```

**Statistiques sur les diamètres**
```json
GET asteroids/_search
{
  "size": 0,
  "aggs": {
    "stats_diametre": {
      "stats": { "field": "diameter" }
    }
  }
}
```

**Proportion NEO vs non-NEO**
```json
GET asteroids/_search
{
  "size": 0,
  "aggs": {
    "repartition_neo": {
      "terms": { "field": "neo" }
    }
  }
}
```

### 6.4 Requête avancée — PHA par classe avec diamètre moyen

```json
GET asteroids/_search
{
  "size": 0,
  "query": { "term": { "pha": true } },
  "aggs": {
    "pha_par_classe": {
      "terms": { "field": "class", "size": 10 },
      "aggs": {
        "diametre_moyen": { "avg": { "field": "diameter" } },
        "top_2": {
          "top_hits": {
            "size": 2,
            "_source": ["name", "diameter", "class"]
          }
        }
      }
    }
  }
}
// Analyse croisée : distribution des PHA par famille orbitale + taille moyenne
```

---

## 7. Phase 5 — Visualisations Kibana

### 7.1 Data View

- Nom : `DataView Asteroids`
- Index pattern : `asteroids`
- Time field : aucun (données statiques)

### 7.2 Visualisations créées

| # | Nom | Type | Insight principal |
|---|-----|------|------------------|
| 1 | Classes d'astéroïdes | Pie/Donut | MBA = 89.3% du dataset |
| 2 | Top 10 diamètres | Bar horizontal | Ceres ~939 km en tête |
| 3 | Nombre de PHA | Metric | 2066 astéroïdes potentiellement dangereux |
| 4 | Nombre de NEO | Metric | Filtre `neo: true` | 22 994 Near Earth Objects |
| 5 | Diamètre moyen par classe | Bar vertical | TNO ~155 km > CEN > TJN > MBA |
| 6 | Distribution magnitude H | Histogram | Distribution en cloche, pic H=15-17 |

### 7.3 Dashboard

Dashboard `Dashboard Astéroïdes NASA` assemblé avec :
- KPIs en ligne 1 (NEO count, PHA count)
- Distribution des classes (Pie)
- Analyses dimensionnelles (barres)
- Filtre interactif sur `class`

---

## 8. Phase 6 — Optimisations

### 8.1 Profile API

Analyse de la requête `term { pha: true }` sur 958 524 documents :

| Shard | Nœud | Temps total |
|-------|------|------------|
| Shard 0 | es03 | 5.2 ms |
| Shard 1 | es01 | 3.6 ms |
| Shard 2 | es02 | 1.4 ms |
| **Requête complète** | — | **62 ms** |

**Observations :**
- Type `TermQuery` sur champ `boolean` — très performant (index inversé binaire)
- `create_weight` (~1.7 ms) : préparation du scorer, exécuté une seule fois
- `build_scorer` (~1.8 ms) : construction de l'itérateur de documents
- Répartition inégale entre shards : normale, dépend de la distribution des données
- **2066 résultats en 62 ms** sur ~1M de documents : performance excellente

### 8.2 Forcemerge

```json
POST asteroids/_forcemerge?max_num_segments=1
```

L'index étant en lecture seule après indexation, la fusion des segments Lucene en 1 segment par shard optimise :
- La vitesse de lecture (moins de fichiers à parcourir)
- L'utilisation du cache OS
- La mémoire heap JVM

### 8.3 Optimisations des settings

```json
PUT asteroids/_settings
{
  "index": { "refresh_interval": "30s" }
}
```
Dataset statique → inutile de refresher toutes les secondes.

```json
PUT asteroids/_settings
{
  "index.search.slowlog.threshold.query.warn": "100ms",
  "index.search.slowlog.threshold.query.info": "50ms"
}
```
Activation du slow log pour identifier les requêtes dépassant 100ms.

---

## 9. Analyse critique

### Points forts

- **Mapping optimisé** : `dynamic: false` + types précis → zéro erreur d'indexation sur 958 524 documents
- **Performance** : 62 ms pour une requête booléenne sur 1M documents grâce aux index inversés Elasticsearch
- **Cluster résilient** : 3 nœuds avec réplication — la perte d'un nœud data ne cause qu'un statut YELLOW, aucune perte de données
- **Indexation optimisée** : désactivation du refresh + batches bulk → ingestion efficace

### Limitations identifiées

- **RAM contrainte** : heap 512 MB par nœud limite les agrégations complexes sur champs `double` (sigma_*)
- **Champs `epoch_cal` / `tp_cal`** : stockés en `keyword` — pas exploitables pour des analyses temporelles. Un parsing en `date` avec format custom aurait permis des analyses sur les époques orbitales
- **Valeurs manquantes** : certains astéroïdes n'ont pas de `diameter` ni `albedo` (diamètre non mesuré) — les agrégations stats sur ces champs sous-représentent la réalité

### Pistes d'amélioration

- Ajouter un **ingest pipeline** pour parser `epoch_cal` en type `date` ES
- Utiliser un **alias** pour pouvoir réindexer sans interruption de service
- Configurer un **ILM (Index Lifecycle Management)** si le dataset est mis à jour régulièrement
- Explorer les **runtime fields** pour calculer à la volée la catégorie de danger (ex: `moid < 0.05 AND diameter > 0.14`)

### Leçons apprises

- Le choix entre `float` et `double` a un impact réel sur la précision des valeurs sigma (ordre de grandeur 1e-12)
- `dynamic: false` est indispensable sur des datasets à schéma connu — il protège contre les erreurs d'ingestion
- La Profile API révèle que les `TermQuery` sur booléens sont les requêtes les plus rapides d'ES
- Le forcemerge sur un index statique est une optimisation simple et très efficace

---

*TP Découverte — Module ELK | ISITECH | Hamza Bouhouch | Juin 2026*

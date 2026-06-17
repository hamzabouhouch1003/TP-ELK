# Démarrage rapide - Chapitre 4

Guide ultra-rapide pour démarrer le TP1 en 5 minutes.

## Option 1: Setup automatique (recommandé)

```bash
cd chapitre-4
./setup.sh
```

Ce script va automatiquement:
1. Vérifier les prérequis (Docker, RAM)
2. Générer les certificats TLS
3. Télécharger les datasets réels (NASA, produits)
4. Lancer le stack Docker
5. Attendre que tout soit prêt
6. Vérifier l'ingestion des données

**Durée**: ~5 minutes (selon votre connexion Internet)

---

## Option 2: Setup manuel

### Étape 1: Certificats TLS (30 secondes)

```bash
cd chapitre-4
./scripts/generate-certs.sh
```

### Étape 2: Télécharger les datasets (2-3 minutes)

```bash
# NASA HTTP Logs (1.5M lignes, ~200MB)
./scripts/download-nasa-logs.sh

# Products CSV (100 lignes)
./scripts/download-products-csv.sh

# API Logs JSON (5000 lignes)
./scripts/generate-api-logs.py 5000 > logstash/data/api-logs.json
```

### Étape 3: Lancer le stack (2 minutes)

```bash
docker-compose up -d
```

### Étape 4: Vérifier (1 minute)

```bash
# Attendre que Elasticsearch soit prêt
curl -k -u elastic:changeme123 https://localhost:9200/_cluster/health

# Lister les index créés (attendre ~30s pour l'ingestion)
curl -k -u elastic:changeme123 https://localhost:9200/_cat/indices?v
```

---

## Accès aux services

Une fois le stack lancé:

| Service | URL | Credentials |
|---------|-----|-------------|
| **Elasticsearch** | https://localhost:9200 | elastic / changeme123 |
| **Kibana** | http://localhost:5601 | elastic / changeme123 |
| **Logstash API** | http://localhost:9600 | - |

---

## Vérifier l'ingestion

```bash
# Compter les documents
curl -k -u elastic:changeme123 https://localhost:9200/_cat/count/products-csv,api-logs-*,nasa-logs-*?v

# Attendu:
# - products-csv: 100 documents
# - api-logs-*: ~5000 documents
# - nasa-logs-*: ~10,000 documents (sample) ou 1.5M (complet)
```

---

## Commandes rapides

```bash
# Logs en temps réel
docker logs -f logstash

# Redémarrer Logstash (après modification pipeline)
docker-compose restart logstash

# Tout arrêter
docker-compose down

# Tout supprimer (données incluses)
docker-compose down -v
```

---

## Problèmes fréquents

### "Connection refused" sur port 9200

**Cause**: Elasticsearch n'est pas encore démarré
**Solution**: Attendre 1-2 minutes, vérifier les logs:
```bash
docker logs es01
```

### "Pipeline parse failure" dans les logs Logstash

**Cause**: Fichier de données manquant
**Solution**: Re-télécharger les datasets:
```bash
./scripts/download-nasa-logs.sh
./scripts/download-products-csv.sh
```

### Pas de documents dans les index

**Cause**: Logstash n'a pas encore fini l'ingestion
**Solution**:
1. Vérifier les logs: `docker logs logstash`
2. Attendre 30 secondes supplémentaires
3. Vérifier que les fichiers existent:
   ```bash
   ls -lh logstash/data/
   ```

---

## Suite

Maintenant que le stack est lancé, vous pouvez:

1. Lire le TP complet: **tp1.md**
2. Explorer les datasets: **DATA-SOURCES.md**
3. Consulter le corrigé: **tp1-correction.md**

---

## Datasets disponibles

| Dataset | Fichier | Volume | Description |
|---------|---------|--------|-------------|
| NASA Logs | `apache-nasa-sample.log` | 10k lignes | Logs HTTP NASA 1995 |
| Products | `products.csv` | 100 lignes | Produits e-commerce |
| API Logs | `api-logs.json` | 5k lignes | Logs API REST |

Pour utiliser le dataset NASA complet (1.5M lignes):
```bash
# Éditer logstash/pipeline/apache-nasa-logs.conf
# Décommenter la section "full" dans input {}
docker-compose restart logstash
```

---

**Bon TP !**

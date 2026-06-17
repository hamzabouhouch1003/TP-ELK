# TP1 - Mise en place d'un environnement Elastic (Version 2 - Approfondie)

**Module ELK - Chapitre 1**
**Durée estimée** : 2 heures
**Elastic Stack version** : 9.4.2

> **Version 2 enrichie** : Cette version approfondit la prise en main de l'environnement Docker et Elasticsearch avec des sections avancées sur le monitoring, le troubleshooting et les optimisations.

## Objectifs

À l'issue de ce TP, vous serez capable de :

- ✓ Déployer un Elastic Stack complet via Docker Compose
- ✓ Maîtriser les commandes Docker avancées (inspect, logs, stats, exec)
- ✓ Comprendre les networks et volumes Docker
- ✓ Vérifier la santé d'un cluster Elasticsearch en profondeur
- ✓ Monitorer les métriques système et JVM
- ✓ Créer et configurer des index avec mappings complexes
- ✓ Indexer des documents via l'API REST et Bulk API
- ✓ Explorer les données dans Kibana
- ✓ Diagnostiquer et résoudre les problèmes courants
- ✓ Optimiser la configuration mémoire
- ✓ Créer votre propre dataset et index

## Prérequis

### Logiciels requis

- **Docker Desktop** (macOS/Windows) ou **Docker Engine** (Linux)
- **Docker Compose** (inclus dans Docker Desktop)
- **Éditeur de texte** : VS Code recommandé
- **Client REST** : curl (CLI) ou Postman/Insomnia (GUI)

### Configuration système minimale

- **RAM** : 16 GB minimum (8 GB alloués à Docker)
- **Disque** : 15 GB d'espace libre
- **CPU** : 2 cores minimum (4 recommandés)

### Vérification de l'installation

```bash
# Vérifier Docker
docker --version
# Attendu: Docker version 24.x ou supérieur

# Vérifier Docker Compose
docker-compose --version
# Attendu: Docker Compose version 2.x ou supérieur

# Vérifier que Docker est démarré
docker ps
# Doit afficher la liste des conteneurs (vide au début)

# Vérifier les ressources allouées à Docker
docker system info | grep -E 'CPUs|Total Memory'
```

---

## Partie 1 : Configuration système

### Étape 1.1 : Augmenter vm.max_map_count

Elasticsearch nécessite un nombre élevé de mappages mémoire. La valeur par défaut du système est généralement trop faible.

#### Sur Linux

```bash
# Vérifier la valeur actuelle
sysctl vm.max_map_count

# Définir temporairement (perdu au redémarrage)
sudo sysctl -w vm.max_map_count=262144

# Définir de manière permanente
echo "vm.max_map_count=262144" | sudo tee -a /etc/sysctl.conf
sudo sysctl -p
```

#### Sur macOS (Docker Desktop)

Docker Desktop pour macOS configure déjà cette valeur automatiquement. Vous pouvez vérifier dans les paramètres Docker Desktop → Resources → Advanced.

Si nécessaire, ajuster via la VM Docker :

```bash
docker run -it --rm --privileged --pid=host alpine:edge nsenter -t 1 -m -u -n -i sh -c "sysctl -w vm.max_map_count=262144"
```

#### Sur Windows (WSL2)

Créer ou éditer le fichier `.wslconfig` dans votre répertoire utilisateur Windows (`C:\Users\<VotreNom>\.wslconfig`) :

```ini
[wsl2]
kernelCommandLine = "sysctl.vm.max_map_count=262144"
```

Ensuite, redémarrer WSL :

```powershell
wsl --shutdown
```

---

## Partie 2 : Déploiement du Stack

### Étape 2.1 : Créer le fichier docker-compose.yml

Créer un fichier `docker-compose.yml` dans le répertoire `chapitre-1/` avec le contenu suivant :

```yaml
version: '3.8'

services:
  es01:
    image: docker.elastic.co/elasticsearch/elasticsearch:9.4.2
    container_name: es01
    environment:
      - node.name=es01
      - cluster.name=docker-cluster
      - discovery.type=single-node
      - bootstrap.memory_lock=true
      - "ES_JAVA_OPTS=-Xms2g -Xmx2g"
      - xpack.security.enabled=false
      - xpack.monitoring.collection.enabled=true
    ulimits:
      memlock:
        soft: -1
        hard: -1
      nofile:
        soft: 65536
        hard: 65536
    volumes:
      - es-data:/usr/share/elasticsearch/data
      - es-logs:/usr/share/elasticsearch/logs
      - es-config:/usr/share/elasticsearch/config
    ports:
      - "9200:9200"
      - "9300:9300"
    networks:
      - elastic
    healthcheck:
      test: ["CMD-SHELL", "curl -f http://localhost:9200/_cluster/health || exit 1"]
      interval: 30s
      timeout: 10s
      retries: 5

  kibana:
    image: docker.elastic.co/kibana/kibana:9.4.2
    container_name: kibana
    environment:
      - ELASTICSEARCH_HOSTS=http://es01:9200
      - SERVER_NAME=kibana
      - SERVER_HOST=0.0.0.0
    ports:
      - "5601:5601"
    networks:
      - elastic
    depends_on:
      - es01
    healthcheck:
      test: ["CMD-SHELL", "curl -f http://localhost:5601/api/status || exit 1"]
      interval: 30s
      timeout: 10s
      retries: 5

volumes:
  es-data:
    driver: local
  es-logs:
    driver: local
  es-config:
    driver: local

networks:
  elastic:
    driver: bridge
```

**Points clés de la configuration :**
- `bootstrap.memory_lock=true` : verrouille la mémoire pour éviter le swapping
- `ES_JAVA_OPTS=-Xms2g -Xmx2g` : alloue 2GB de heap JVM (min=max pour éviter la fragmentation)
- `ulimits` : augmente les limites système
- `volumes` : persiste les données, logs et config
- `healthcheck` : permet à Docker de vérifier automatiquement la santé des services

### Étape 2.2 : Lancer la stack

```bash
# Se placer dans le répertoire chapitre-1
cd chapitre-1

# Lancer les conteneurs en arrière-plan
docker-compose up -d

# Vérifier que les conteneurs sont démarrés
docker-compose ps
```

**Sortie attendue** :
```
NAME                    SERVICE             STATUS              PORTS
es01                    es01                running (healthy)   0.0.0.0:9200->9200/tcp, 0.0.0.0:9300->9300/tcp
kibana                  kibana              running (healthy)   0.0.0.0:5601->5601/tcp
```

### Étape 2.3 : Suivre les logs de démarrage

```bash
# Suivre tous les logs
docker-compose logs -f

# Suivre uniquement Elasticsearch
docker-compose logs -f es01

# Suivre uniquement Kibana
docker-compose logs -f kibana

# Afficher les 100 dernières lignes de logs
docker-compose logs --tail=100 es01
```

**Attendez** que Elasticsearch affiche :
```
"message":"started"
```

Et que Kibana affiche :
```
"message":"http server running at http://0.0.0.0:5601"
```

Appuyez sur `Ctrl+C` pour arrêter de suivre les logs.

---

## Partie 3 : Vérification et exploration

### Étape 3.1 : Vérifier la santé du cluster

```bash
# Via curl
curl -X GET "localhost:9200/_cat/health?v&pretty"
```

**Sortie attendue** :
```
epoch      timestamp cluster        status node.total node.data shards pri relo init unassign pending_tasks max_task_wait_time active_shards_percent
1718365200 10:00:00  docker-cluster green           1         1      1   1    0    0        0             0                  -                100.0%
```

**Points à vérifier** :
- `status`: doit être `green` (ou `yellow` si mono-node avec replicas)
- `node.total`: 1 (un seul nœud dans notre config)

### Étape 3.2 : Obtenir des informations sur le cluster

```bash
# Informations générales
curl -X GET "localhost:9200/"

# Lister les nœuds
curl -X GET "localhost:9200/_cat/nodes?v"

# Lister les index existants
curl -X GET "localhost:9200/_cat/indices?v"

# Afficher la configuration du cluster
curl -X GET "localhost:9200/_cluster/settings?include_defaults=true&pretty"
```

### Étape 3.3 : Accéder à Kibana

Ouvrir un navigateur et aller à : **http://localhost:5601**

Si la sécurité est activée (par défaut en 9.x), un token d'enrollment peut être requis au premier démarrage. Dans notre config, nous avons désactivé la sécurité pour simplifier le TP (`xpack.security.enabled=false`).

---

## Partie 4 : Docker avancé - Inspection et gestion

### Étape 4.1 : Inspecter les conteneurs

```bash
# Afficher les détails complets d'un conteneur
docker inspect es01

# Afficher uniquement l'IP du conteneur
docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' es01

# Afficher les variables d'environnement
docker inspect -f '{{.Config.Env}}' es01

# Afficher les volumes montés
docker inspect -f '{{.Mounts}}' es01

# Afficher l'état de santé
docker inspect -f '{{.State.Health.Status}}' es01
```

**Exercice 4.1.1** : Quelle est l'adresse IP du conteneur Elasticsearch dans le network Docker ?

**Exercice 4.1.2** : Quel est l'état de santé actuel du conteneur ?

### Étape 4.2 : Statistiques temps réel

```bash
# Statistiques en temps réel pour tous les conteneurs
docker stats

# Statistiques pour un conteneur spécifique
docker stats es01

# Une seule capture (pas de streaming)
docker stats --no-stream
```

**Exercice 4.2.1** : Quelle quantité de RAM Elasticsearch utilise-t-il actuellement ?

**Exercice 4.2.2** : Quel est le pourcentage d'utilisation CPU ?

### Étape 4.3 : Accéder au shell d'un conteneur

```bash
# Ouvrir un shell bash dans le conteneur Elasticsearch
docker exec -it es01 /bin/bash

# Une fois dans le conteneur, vous pouvez :
# - Explorer le filesystem
ls -la /usr/share/elasticsearch/

# - Vérifier les processus
ps aux

# - Lire les fichiers de configuration
cat /usr/share/elasticsearch/config/elasticsearch.yml

# - Vérifier les logs
tail -f /usr/share/elasticsearch/logs/docker-cluster.log

# Sortir du conteneur
exit
```

**Exercice 4.3.1** : Combien de fichiers de données (*.dat) se trouvent dans `/usr/share/elasticsearch/data/` ?

### Étape 4.4 : Gérer les volumes Docker

```bash
# Lister tous les volumes
docker volume ls

# Inspecter un volume
docker volume inspect chapitre-1_es-data

# Afficher la taille d'un volume
docker system df -v | grep chapitre-1_es-data
```

**Exercice 4.4.1** : Quel est le chemin système du volume `es-data` sur votre machine hôte ?

### Étape 4.5 : Inspecter le network Docker

```bash
# Lister les networks
docker network ls

# Inspecter le network elastic
docker network inspect chapitre-1_elastic

# Afficher les conteneurs connectés
docker network inspect -f '{{range .Containers}}{{.Name}} {{end}}' chapitre-1_elastic
```

**Exercice 4.5.1** : Quel est le subnet (plage d'IP) du network `elastic` ?

---

## Partie 5 : Monitoring et métriques Elasticsearch

### Étape 5.1 : Cluster Health API

```bash
# Santé globale avec détails
curl -X GET "localhost:9200/_cluster/health?pretty"

# Santé au niveau des index
curl -X GET "localhost:9200/_cluster/health?level=indices&pretty"

# Santé au niveau des shards
curl -X GET "localhost:9200/_cluster/health?level=shards&pretty"
```

**Exercice 5.1.1** : Combien d'index actifs sont présents dans le cluster ?

### Étape 5.2 : Cluster Stats

```bash
# Statistiques complètes du cluster
curl -X GET "localhost:9200/_cluster/stats?human&pretty"
```

**Réponse contient** :
- Nombre de nœuds
- Nombre d'index, documents, taille totale
- Statistiques des shards
- Informations OS et JVM

**Exercice 5.2.1** : Quelle est la taille totale occupée par les données Elasticsearch ?

### Étape 5.3 : Node Stats

```bash
# Statistiques d'un nœud
curl -X GET "localhost:9200/_nodes/stats?pretty"

# Statistiques JVM uniquement
curl -X GET "localhost:9200/_nodes/stats/jvm?pretty"

# Statistiques de la mémoire
curl -X GET "localhost:9200/_nodes/stats/jvm?filter_path=nodes.*.jvm.mem&pretty"

# Statistiques des thread pools
curl -X GET "localhost:9200/_nodes/stats/thread_pool?pretty"
```

**Exercice 5.3.1** : Quel est le pourcentage de heap JVM utilisé ?

**Exercice 5.3.2** : Combien de garbage collections ont eu lieu depuis le démarrage ?

### Étape 5.4 : Index Stats

```bash
# Créer un index de test d'abord
curl -X PUT "localhost:9200/test-monitoring"

# Statistiques d'un index
curl -X GET "localhost:9200/test-monitoring/_stats?pretty"

# Statistiques de tous les index
curl -X GET "localhost:9200/_all/_stats?pretty"

# Statistiques spécifiques (search, indexing)
curl -X GET "localhost:9200/_all/_stats/search,indexing?pretty"
```

**Exercice 5.4.1** : Combien de requêtes de recherche ont été exécutées sur l'index `test-monitoring` ?

### Étape 5.5 : Monitoring avec _cat APIs

Les `_cat` APIs offrent une vue human-friendly des métriques :

```bash
# Thread pools
curl -X GET "localhost:9200/_cat/thread_pool?v&h=node_name,name,active,queue,rejected"

# Allocation des shards
curl -X GET "localhost:9200/_cat/allocation?v"

# Segments
curl -X GET "localhost:9200/_cat/segments?v"

# Pending tasks
curl -X GET "localhost:9200/_cat/pending_tasks?v"

# Recovery status
curl -X GET "localhost:9200/_cat/recovery?v&active_only=true"

# Plugins installés
curl -X GET "localhost:9200/_cat/plugins?v"
```

**Exercice 5.5.1** : Combien de tâches sont actuellement en attente (pending) ?

---

## Partie 6 : Créer et manipuler un index

### Étape 6.1 : Créer un index avec mapping explicite

Nous allons créer un index `products` pour stocker des produits.

**Via Kibana Dev Tools** (recommandé) :

1. Aller dans **Menu** (☰) → **Management** → **Dev Tools**
2. Saisir la requête suivante :

```json
PUT /products
{
  "settings": {
    "number_of_shards": 1,
    "number_of_replicas": 0,
    "refresh_interval": "1s"
  },
  "mappings": {
    "properties": {
      "name": {
        "type": "text",
        "fields": {
          "keyword": {
            "type": "keyword"
          }
        }
      },
      "description": {
        "type": "text"
      },
      "price": {
        "type": "float"
      },
      "in_stock": {
        "type": "boolean"
      },
      "category": {
        "type": "keyword"
      },
      "tags": {
        "type": "keyword"
      },
      "created_at": {
        "type": "date"
      }
    }
  }
}
```

3. Cliquer sur le bouton **▶** (play) ou appuyer sur `Ctrl+Enter`

**Réponse attendue** :
```json
{
  "acknowledged": true,
  "shards_acknowledged": true,
  "index": "products"
}
```

### Étape 6.2 : Vérifier la création de l'index

```bash
curl -X GET "localhost:9200/_cat/indices?v"
```

**Sortie attendue** :
```
health status index    uuid                   pri rep docs.count docs.deleted store.size pri.store.size
yellow open   products AbC123XyZ...           1   0          0            0       225b           225b
```

**Note** : `yellow` est normal avec 0 replicas sur un seul nœud.

### Étape 6.3 : Consulter le mapping

```json
GET /products/_mapping
```

Vérifier que tous les champs sont bien définis avec les types corrects.

### Étape 6.4 : Consulter les settings

```json
GET /products/_settings
```

**Exercice 6.4.1** : Quel est l'intervalle de refresh configuré ?

---

## Partie 7 : Indexer des documents

### Étape 7.1 : Indexer un document avec ID auto-généré

```json
POST /products/_doc
{
  "name": "Laptop Dell XPS 15",
  "description": "Powerful laptop with 16GB RAM and 512GB SSD",
  "price": 1299.99,
  "in_stock": true,
  "category": "Electronics",
  "tags": ["laptop", "dell", "xps"],
  "created_at": "2026-06-14T10:00:00"
}
```

**Réponse** :
```json
{
  "_index": "products",
  "_id": "AbC123...",
  "_version": 1,
  "result": "created",
  "_shards": {
    "total": 1,
    "successful": 1,
    "failed": 0
  }
}
```

Notez l'`_id` généré automatiquement.

### Étape 7.2 : Indexer un document avec ID spécifique

```json
PUT /products/_doc/1
{
  "name": "Mechanical Keyboard",
  "description": "RGB mechanical keyboard with Cherry MX switches",
  "price": 149.99,
  "in_stock": true,
  "category": "Accessories",
  "tags": ["keyboard", "mechanical", "rgb"],
  "created_at": "2026-06-14T10:15:00"
}
```

### Étape 7.3 : Indexer plusieurs documents en bulk

L'API `_bulk` permet d'indexer plusieurs documents en une seule requête.

```json
POST /products/_bulk
{"index":{"_id":"2"}}
{"name":"Wireless Mouse","description":"Ergonomic wireless mouse with 6 buttons","price":39.99,"in_stock":true,"category":"Accessories","tags":["mouse","wireless"],"created_at":"2026-06-14T10:20:00"}
{"index":{"_id":"3"}}
{"name":"USB-C Hub","description":"7-in-1 USB-C hub with HDMI, USB 3.0, SD card reader","price":49.99,"in_stock":false,"category":"Accessories","tags":["usb-c","hub","adapter"],"created_at":"2026-06-14T10:25:00"}
{"index":{"_id":"4"}}
{"name":"External SSD 1TB","description":"Portable SSD with read speeds up to 1050MB/s","price":129.99,"in_stock":true,"category":"Storage","tags":["ssd","storage","portable"],"created_at":"2026-06-14T10:30:00"}
```

**Important** : Le format bulk nécessite une ligne de métadonnées suivie d'une ligne de document, et **doit se terminer par un retour à la ligne**.

### Étape 7.4 : Vérifier le nombre de documents

```json
GET /products/_count
```

**Réponse attendue** :
```json
{
  "count": 5,
  "_shards": {
    "total": 1,
    "successful": 1,
    "skipped": 0,
    "failed": 0
  }
}
```

### Étape 7.5 (Optionnel) : Indexation à grande échelle

**Pour aller plus loin** : Si vous souhaitez tester l'indexation avec un dataset plus conséquent (10,000 produits) et observer l'impact sur les statistiques, les segments et les performances, utilisez le script Python fourni.

**Pourquoi faire cet exercice optionnel ?**
- Observer des statistiques réalistes (taille index, nombre de segments)
- Tester l'impact du `_forcemerge` sur un vrai dataset
- Comprendre le comportement d'Elasticsearch à l'échelle

#### Étape 7.5.1 : Installer les dépendances Python

```bash
pip install faker requests
```

#### Étape 7.5.2 : Générer le dataset

```bash
# Générer uniquement le fichier JSON (10,000 produits)
python3 tp1-dataset.py

# OU générer et indexer directement
python3 tp1-dataset.py --index
```

**Temps de génération** : ~30 secondes
**Temps d'indexation** : ~10-20 secondes pour 10k docs

#### Étape 7.5.3 : Vérifier l'indexation

```bash
GET /products/_count
```

**Résultat attendu** : `{"count": 10005}` (5 produits manuels + 10,000 générés)

#### Étape 7.5.4 : Consulter les statistiques

```bash
GET /products/_stats?human
```

**Observez** :
- **`store.size`** : ~5-10 MB (vs quelques KB avec 5 docs)
- **`segments.count`** : 10-20 segments (vs 1-2 avec 5 docs)
- **`docs.count`** : 10,005 documents

#### Étape 7.5.5 : Tester l'impact du forcemerge

**Avant forcemerge** :

```bash
GET /products/_stats/segments
```

**Segments avant** : ~15 segments

**Exécuter le forcemerge** :

```bash
POST /products/_forcemerge?max_num_segments=1
```

**Attendre 10-30 secondes**, puis vérifier :

```bash
GET /products/_stats/segments
```

**Segments après** : 1 segment

**Résultat** : Vous devriez observer une réduction de la taille sur disque et une amélioration des performances de recherche.

**Note** : Vous pouvez continuer le TP avec les 5 produits de base ou utiliser le dataset étendu pour les exercices suivants.

---

## Partie 8 : Rechercher des documents

### Étape 8.1 : Récupérer tous les documents

```json
GET /products/_search
{
  "query": {
    "match_all": {}
  }
}
```

### Étape 8.2 : Recherche full-text

Rechercher tous les produits contenant "keyboard" dans le nom ou la description :

```json
GET /products/_search
{
  "query": {
    "multi_match": {
      "query": "keyboard",
      "fields": ["name", "description"]
    }
  }
}
```

### Étape 8.3 : Filtrer par catégorie

```json
GET /products/_search
{
  "query": {
    "term": {
      "category": "Accessories"
    }
  }
}
```

### Étape 8.4 : Recherche avec plage de prix

Trouver les produits entre 50€ et 200€ :

```json
GET /products/_search
{
  "query": {
    "range": {
      "price": {
        "gte": 50,
        "lte": 200
      }
    }
  }
}
```

### Étape 8.5 : Combiner plusieurs critères (bool query)

Produits en stock ET prix < 100€ :

```json
GET /products/_search
{
  "query": {
    "bool": {
      "must": [
        {
          "term": {
            "in_stock": true
          }
        }
      ],
      "filter": [
        {
          "range": {
            "price": {
              "lt": 100
            }
          }
        }
      ]
    }
  }
}
```

---

## Partie 9 : Explorer dans Kibana

### Étape 9.1 : Créer un Data View (Index Pattern)

1. Dans Kibana, aller dans **Menu** → **Management** → **Stack Management**
2. Sous **Kibana**, sélectionner **Data Views**
3. Cliquer sur **Create data view**
4. Saisir :
   - **Name** : `Products`
   - **Index pattern** : `products`
   - **Timestamp field** : `created_at`
5. Cliquer sur **Save data view to Kibana**

### Étape 9.2 : Explorer les données dans Discover

1. Aller dans **Menu** → **Analytics** → **Discover**
2. Sélectionner le data view **Products** dans le menu déroulant en haut
3. Observer les documents indexés
4. Dans la barre de recherche (KQL), essayer :
   ```
   category: "Accessories"
   ```
   ```
   price > 100 and in_stock: true
   ```

### Étape 9.3 : Ajouter des colonnes

1. Dans la liste des **Available fields** (à gauche), cliquer sur les champs :
   - `name`
   - `price`
   - `category`
   - `in_stock`
2. Les colonnes s'ajoutent automatiquement au tableau

### Étape 9.4 : Sauvegarder la recherche

1. Cliquer sur **Save** en haut à droite
2. Donner un nom : "Products overview"
3. Cliquer sur **Save**

---

## Partie 10 : Opérations de gestion

### Étape 10.1 : Mettre à jour un document

```json
POST /products/_update/1
{
  "doc": {
    "price": 139.99,
    "in_stock": false
  }
}
```

### Étape 10.2 : Supprimer un document

```json
DELETE /products/_doc/4
```

### Étape 10.3 : Consulter les statistiques de l'index

```json
GET /products/_stats
```

### Étape 10.4 : Rafraîchir l'index

```json
POST /products/_refresh
```

**Note** : Par défaut, Elasticsearch rafraîchit les index toutes les secondes. Cette commande force un rafraîchissement immédiat.

### Étape 10.5 : Flush (écriture sur disque)

```json
POST /products/_flush
```

Force l'écriture de toutes les données en mémoire vers le disque.

### Étape 10.6 : Force merge (optimisation)

```json
POST /products/_forcemerge?max_num_segments=1
```

Fusionne les segments Lucene pour optimiser les performances de lecture.

---

## Partie 11 : Troubleshooting avancé

### Étape 11.1 : Analyser les requêtes lentes

```bash
# Activer le slow log pour les recherches (seuil: 500ms)
curl -X PUT "localhost:9200/products/_settings" -H 'Content-Type: application/json' -d'
{
  "index.search.slowlog.threshold.query.warn": "500ms",
  "index.search.slowlog.threshold.query.info": "200ms",
  "index.search.slowlog.threshold.fetch.warn": "500ms",
  "index.indexing.slowlog.threshold.index.warn": "500ms"
}
'

# Vérifier les slow logs
docker exec es01 tail -f /usr/share/elasticsearch/logs/docker-cluster_index_search_slowlog.log
```

### Étape 11.2 : Diagnostiquer les problèmes de mémoire

```bash
# Vérifier l'utilisation heap JVM
curl -X GET "localhost:9200/_nodes/stats/jvm?filter_path=nodes.*.jvm.mem.heap_*&pretty"

# Vérifier les garbage collections
curl -X GET "localhost:9200/_nodes/stats/jvm?filter_path=nodes.*.jvm.gc&pretty"

# Vérifier les circuit breakers
curl -X GET "localhost:9200/_nodes/stats/breaker?pretty"
```

**Exercice 11.2.1** : Si le heap atteint 85%, que se passe-t-il ?

**Réponse** : Les circuit breakers commencent à rejeter les requêtes pour éviter l'OutOfMemory.

### Étape 11.3 : Analyser un crash de conteneur

```bash
# Si le conteneur crashe et redémarre en boucle
docker ps -a

# Consulter les logs du dernier crash
docker logs --tail=200 es01

# Vérifier les raisons du dernier arrêt
docker inspect es01 | grep -A 10 "State"
```

### Étape 11.4 : Débugger une requête avec Explain API

```json
GET /products/_explain/1
{
  "query": {
    "match": {
      "name": "keyboard"
    }
  }
}
```

Affiche le détail du calcul du score pour comprendre pourquoi un document est retourné.

### Étape 11.5 : Vérifier les hot threads

```bash
# Identifier les threads qui consomment le plus de CPU
curl -X GET "localhost:9200/_nodes/hot_threads"
```

---

## Partie 12 : Optimisation de la configuration mémoire

### Étape 12.1 : Comprendre le heap sizing

**Règle générale** :
- Heap JVM = 50% de la RAM disponible
- Maximum 30-32GB (à cause du compressed oops)
- Xms = Xmx (évite la fragmentation)

**Notre config actuelle** : 2GB heap (`-Xms2g -Xmx2g`) pour un système avec 8GB RAM total.

### Étape 12.2 : Modifier le heap size

Éditer `docker-compose.yml` :

```yaml
environment:
  - "ES_JAVA_OPTS=-Xms4g -Xmx4g"  # Augmenté à 4GB
```

Redémarrer :

```bash
docker-compose down
docker-compose up -d
```

Vérifier :

```bash
curl -X GET "localhost:9200/_nodes/stats/jvm?filter_path=nodes.*.jvm.mem.heap_max_in_bytes&pretty"
```

**Exercice 12.2.1** : Quelle est la taille heap après modification ?

### Étape 12.3 : Monitoring du garbage collection

```bash
# GC stats détaillées
curl -X GET "localhost:9200/_nodes/stats/jvm?filter_path=nodes.*.jvm.gc.collectors&pretty"
```

**Indicateurs importants** :
- `collection_count` : nombre de GC
- `collection_time_in_millis` : temps total passé en GC
- Si `collection_time` augmente rapidement → problème mémoire

---

## Partie 13 : Exercices pratiques guidés

### Exercice 13.1 : Simuler un crash et recovery

**Objectif** : Comprendre comment Elasticsearch récupère après un arrêt brutal.

1. Indexer 100 documents dans un nouvel index :

```bash
# Créer un script bash pour indexer 100 docs
for i in {1..100}; do
  curl -X POST "localhost:9200/test-recovery/_doc" -H 'Content-Type: application/json' -d "{\"id\":$i,\"data\":\"test-$i\"}"
done
```

2. Vérifier le nombre de documents :

```json
GET /test-recovery/_count
```

3. Arrêter brutalement Elasticsearch :

```bash
docker kill es01
```

4. Redémarrer :

```bash
docker start es01
```

5. Attendre le démarrage et vérifier que les données sont toujours là :

```json
GET /test-recovery/_count
```

**Question** : Les données sont-elles toujours présentes ? Pourquoi ?

**Réponse attendue** : Oui, grâce au translog qui persiste les opérations sur disque avant l'indexation.

### Exercice 13.2 : Créer votre propre dataset

**Objectif** : Créer un index pour un cas d'usage personnel (films, livres, recettes, etc.)

**Exemple : Index de films**

1. Créer le mapping :

```json
PUT /movies
{
  "mappings": {
    "properties": {
      "title": {
        "type": "text",
        "fields": {
          "keyword": {
            "type": "keyword"
          }
        }
      },
      "director": {
        "type": "keyword"
      },
      "release_year": {
        "type": "integer"
      },
      "genres": {
        "type": "keyword"
      },
      "rating": {
        "type": "float"
      },
      "synopsis": {
        "type": "text"
      }
    }
  }
}
```

2. Indexer au moins 10 films :

```json
POST /movies/_bulk
{"index":{"_id":"1"}}
{"title":"Inception","director":"Christopher Nolan","release_year":2010,"genres":["Sci-Fi","Thriller"],"rating":8.8,"synopsis":"A thief who steals corporate secrets through dream-sharing technology"}
{"index":{"_id":"2"}}
{"title":"The Matrix","director":"Wachowski Brothers","release_year":1999,"genres":["Sci-Fi","Action"],"rating":8.7,"synopsis":"A computer hacker learns the shocking truth about reality"}
```

3. Créer 3 requêtes de recherche intéressantes :

- Recherche par genre
- Recherche full-text dans le synopsis
- Films sortis dans les années 2000-2010 avec rating > 8.0

4. Créer un Data View dans Kibana et explorer vos données.

**Livrables** :
- Mapping complet
- Au moins 10 documents
- 3 requêtes de recherche avec résultats

### Exercice 13.3 : Benchmark de performance

**Objectif** : Mesurer l'impact du bulk size sur les performances d'indexation.

1. Créer un index de test :

```json
PUT /perf-test
{
  "settings": {
    "number_of_shards": 1,
    "number_of_replicas": 0,
    "refresh_interval": "30s"
  },
  "mappings": {
    "properties": {
      "message": { "type": "text" },
      "timestamp": { "type": "date" }
    }
  }
}
```

2. Tester l'indexation avec différentes tailles de bulk :

**Test 1 : bulk_size = 100**

```bash
time for i in {1..1000}; do
  curl -s -X POST "localhost:9200/perf-test/_doc" -H 'Content-Type: application/json' -d '{"message":"test","timestamp":"2026-06-14T10:00:00"}' > /dev/null
done
```

**Test 2 : bulk_size = 1000 (via bulk API)**

Créer un fichier `bulk-1000.json` avec 1000 lignes, puis :

```bash
time curl -s -X POST "localhost:9200/perf-test/_bulk" -H 'Content-Type: application/x-ndjson' --data-binary @bulk-1000.json > /dev/null
```

**Question** : Quelle méthode est la plus rapide ? Pourquoi ?

---

## Partie 14 : Mini-projet final

**Objectif** : Créer un système complet de bout en bout.

### Contexte

Vous devez créer un système de gestion d'inventaire pour une bibliothèque.

### Exigences

1. **Index `library-books`** avec :
   - `title` (text + keyword)
   - `author` (keyword)
   - `isbn` (keyword)
   - `published_year` (integer)
   - `genres` (keyword array)
   - `available` (boolean)
   - `rating` (float)
   - `num_pages` (integer)
   - `language` (keyword)

2. **Données** : Indexer au moins 20 livres réalistes

3. **Requêtes** :
   - Recherche full-text sur titre et auteur
   - Filtrer par genre
   - Filtrer par disponibilité
   - Livres publiés après 2010 avec rating > 4.0
   - Agrégation : nombre de livres par genre
   - Agrégation : note moyenne par auteur

4. **Kibana Dashboard** :
   - Graphique : distribution des livres par genre (pie chart)
   - Graphique : évolution du nombre de publications par année (histogram)
   - Graphique : top 10 auteurs par nombre de livres (bar chart)

5. **Bonus** :
   - Ajouter un champ `location` (geo_point) pour la position physique du livre dans la bibliothèque
   - Implémenter un système de recommandation simple basé sur les genres

### Livrables attendus

- Fichier `library-mapping.json` avec le mapping complet
- Fichier `library-data.json` avec les 20+ livres au format bulk
- Fichier `library-queries.json` avec toutes les requêtes
- Screenshots du Dashboard Kibana

---

## Partie 15 : Configuration Logstash (Bonus)

### Étape 15.1 : Créer un fichier de configuration Logstash

Créer un fichier `logstash/pipeline/logstash.conf` :

```ruby
input {
  file {
    path => "/usr/share/logstash/data/sample.log"
    start_position => "beginning"
    sincedb_path => "/dev/null"
  }
}

filter {
  grok {
    match => { "message" => "%{COMBINEDAPACHELOG}" }
  }
  date {
    match => [ "timestamp", "dd/MMM/yyyy:HH:mm:ss Z" ]
  }
  geoip {
    source => "clientip"
  }
}

output {
  elasticsearch {
    hosts => ["es01:9200"]
    index => "apache-logs-%{+YYYY.MM.dd}"
  }
  stdout {
    codec => rubydebug
  }
}
```

### Étape 15.2 : Créer un fichier de log d'exemple

Créer `logstash/data/sample.log` :

```
192.168.1.100 - - [14/Jun/2026:10:00:00 +0000] "GET /index.html HTTP/1.1" 200 2326
192.168.1.101 - - [14/Jun/2026:10:01:00 +0000] "POST /api/login HTTP/1.1" 401 0
192.168.1.102 - - [14/Jun/2026:10:02:00 +0000] "GET /products HTTP/1.1" 200 15234
```

### Étape 15.3 : Ajouter Logstash au docker-compose.yml

```yaml
  logstash:
    image: docker.elastic.co/logstash/logstash:9.4.2
    container_name: logstash
    volumes:
      - ./logstash/pipeline:/usr/share/logstash/pipeline
      - ./logstash/data:/usr/share/logstash/data
    networks:
      - elastic
    depends_on:
      - es01
```

Relancer :

```bash
docker-compose up -d
```

### Étape 15.4 : Vérifier l'ingestion

```bash
# Suivre les logs Logstash
docker-compose logs -f logstash

# Vérifier que l'index a été créé
curl -X GET "localhost:9200/_cat/indices?v" | grep apache

# Rechercher dans l'index
GET /apache-logs-*/_search
```

---

## Troubleshooting

### Problème : Elasticsearch ne démarre pas

**Symptôme** : Le conteneur redémarre en boucle

**Solutions** :
1. Vérifier `vm.max_map_count` :
   ```bash
   sysctl vm.max_map_count
   # Doit être >= 262144
   ```

2. Vérifier la RAM allouée à Docker (minimum 4GB, recommandé 8GB)

3. Consulter les logs :
   ```bash
   docker-compose logs es01
   ```

4. Vérifier l'espace disque :
   ```bash
   df -h
   ```

### Problème : Kibana affiche "Kibana server is not ready yet"

**Solution** : Attendre quelques minutes. Kibana démarre après Elasticsearch. Consulter les logs :

```bash
docker-compose logs kibana
```

### Problème : Port 9200 ou 5601 déjà utilisé

**Symptôme** : Erreur `bind: address already in use`

**Solution** : Modifier les ports dans `docker-compose.yml` :

```yaml
ports:
  - "9201:9200"  # Au lieu de 9200:9200
```

### Problème : Erreur "Content-Type header [application/x-www-form-urlencoded] is not supported"

**Solution** : Ajouter le header `-H 'Content-Type: application/json'` dans vos requêtes curl.

### Problème : Réponse 403 Forbidden ou 401 Unauthorized

**Cause** : La sécurité est activée (par défaut en 9.x)

**Solution temporaire pour développement** : Désactiver la sécurité dans `docker-compose.yml` :

```yaml
environment:
  - xpack.security.enabled=false
```

**Solution recommandée** : Configurer l'authentification (voir Chapitre 4).

### Problème : Heap size trop élevé

**Symptôme** : Elasticsearch ne démarre pas avec un heap > 32GB

**Solution** : Ne jamais dépasser 30-32GB de heap. Utilisez le reste de la RAM pour le filesystem cache.

### Problème : Performance dégradée

**Diagnostics** :

```bash
# Vérifier les slow logs
docker exec es01 tail /usr/share/elasticsearch/logs/docker-cluster_index_search_slowlog.log

# Vérifier les hot threads
curl -X GET "localhost:9200/_nodes/hot_threads"

# Vérifier les pending tasks
curl -X GET "localhost:9200/_cat/pending_tasks?v"
```

---

## Nettoyage

### Arrêter les conteneurs

```bash
docker-compose stop
```

### Arrêter et supprimer les conteneurs

```bash
docker-compose down
```

### Supprimer également les volumes (données)

```bash
docker-compose down -v
```

**Attention** : Cette commande supprime toutes les données Elasticsearch.

### Nettoyage complet Docker

```bash
# Supprimer les images inutilisées
docker image prune -a

# Supprimer tout (conteneurs, réseaux, volumes, images)
docker system prune -a --volumes
```

---

## Critères de validation du TP

Vous avez réussi le TP si :

- [ ] Le cluster Elasticsearch est en `green` ou `yellow`
- [ ] Kibana est accessible sur http://localhost:5601
- [ ] L'index `products` contient au moins 5 documents
- [ ] Vous pouvez effectuer des recherches via Dev Tools
- [ ] Vous avez créé un Data View dans Kibana
- [ ] Vous pouvez visualiser les documents dans Discover
- [ ] Vous maîtrisez les commandes Docker avancées (inspect, stats, exec)
- [ ] Vous savez monitorer les métriques Elasticsearch
- [ ] Vous avez complété l'exercice de création de votre propre dataset
- [ ] Vous avez réalisé le mini-projet final (bibliothèque)
- [ ] (Bonus) Logstash ingère des logs avec succès

---

## Pour aller plus loin

- Essayer d'autres types de requêtes (aggregations, suggester, highlighting)
- Créer une visualisation simple dans Kibana (pie chart par catégorie)
- Configurer un index template pour automatiser le mapping
- Tester l'API `_reindex` pour copier des données entre index
- Explorer les APIs de monitoring (`_cluster/health`, `_nodes/stats`)
- Configurer des alertes dans Kibana
- Tester le snapshot et restore pour les backups
- Déployer un cluster multi-nodes (3 nœuds)
- Implémenter des ingest pipelines pour transformer les données

---

## Ressources

- [Documentation Elasticsearch 9.x](https://www.elastic.co/guide/en/elasticsearch/reference/current/index.html)
- [Documentation Kibana 9.x](https://www.elastic.co/guide/en/kibana/current/index.html)
- [Query DSL Reference](https://www.elastic.co/guide/en/elasticsearch/reference/current/query-dsl.html)
- [Mapping Reference](https://www.elastic.co/guide/en/elasticsearch/reference/current/mapping.html)
- [Docker Best Practices](https://www.elastic.co/guide/en/elasticsearch/reference/current/docker.html)
- [JVM Settings](https://www.elastic.co/guide/en/elasticsearch/reference/current/jvm-settings.html)
- [Monitoring Elasticsearch](https://www.elastic.co/guide/en/elasticsearch/reference/current/monitor-elasticsearch-cluster.html)

---

**Bon travail !**

N'hésitez pas à poser des questions si vous rencontrez des difficultés.

**Version 2 - Juin 2026**

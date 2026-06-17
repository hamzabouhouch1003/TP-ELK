# TP1 - Mise en place d'un cluster et optimisation

**Module ELK - Chapitre 3**
**Durée estimée** : 4-5 heures
**Elastic Stack version** : 9.4.2

## Objectifs

À l'issue de ce TP, vous serez capable de :

- Déployer un cluster Elasticsearch multi-nœuds (3 nœuds)
- Comprendre et configurer les rôles de nœuds (master, data, ingest, coordinating)
- Gérer les shards primaires et replicas
- Configurer l'allocation et le routing des shards
- Mettre en place un système de snapshot/restore avec MinIO
- Effectuer un rolling restart sans perte de service
- Monitorer la santé du cluster en profondeur
- Optimiser les performances du cluster
- Gérer les situations de failover et split-brain

## Prérequis

### Logiciels requis

- **Docker Desktop** (macOS/Windows) ou **Docker Engine** (Linux)
- **Docker Compose** v2.x
- **Client REST** : curl ou Postman
- Avoir complété le TP1 du Chapitre 1

### Configuration système minimale

- **RAM** : **16 GB minimum** (10 GB alloués à Docker)
- **Disque** : 20 GB d'espace libre
- **CPU** : 4 cores minimum

**Important** : Avec Docker, un cluster 3 nœuds consomme ~6-8 GB de RAM (2 GB heap × 3 + overhead).

### Vérification

```bash
# Vérifier la mémoire disponible
docker system info | grep "Total Memory"
# Minimum : 10 GB

# Vérifier l'espace disque
df -h
```

---

## Partie 1 : Architecture du cluster

### Étape 1.1 : Comprendre l'architecture

Notre cluster sera composé de :

**3 nœuds Elasticsearch** :
- **es01** : Master-eligible + Data + Ingest (port 9200)
- **es02** : Data + Ingest (port 9201)
- **es03** : Data + Ingest (port 9202)

**1 instance Kibana** :
- Interface de monitoring et gestion (port 5601)

**1 instance MinIO** :
- Stockage S3-compatible pour snapshots (ports 9000, 9001)

### Étape 1.2 : Rôles des nœuds

| Rôle | Description | Nœuds |
|------|-------------|-------|
| **master** | Éligible à être master (gestion cluster) | es01 |
| **data** | Stocke les données et exécute les requêtes | es01, es02, es03 |
| **ingest** | Traite les pipelines d'ingestion | es01, es02, es03 |

**Master node** :
- Gère la structure du cluster (création/suppression index)
- Alloue les shards aux nœuds
- Maintient l'état du cluster

**Data nodes** :
- Stockent les documents
- Exécutent les recherches et agrégations
- Indexent les nouveaux documents

**Ingest nodes** :
- Appliquent les transformations avant indexation
- Exécutent les ingest pipelines

### Étape 1.3 : Configuration discovery

**Discovery** : mécanisme permettant aux nœuds de se trouver et former un cluster.

Configuration utilisée :
```yaml
discovery.seed_hosts: es01,es02,es03
cluster.initial_master_nodes: es01
```

- `seed_hosts` : liste des nœuds à contacter au démarrage
- `initial_master_nodes` : nœuds éligibles master au bootstrap

---

## Partie 2 : Déploiement du cluster

### Étape 2.1 : Lancer le cluster

```bash
# Se placer dans le répertoire chapitre-3
cd chapitre-3

# Lancer le cluster
docker-compose -f docker-compose-cluster.yml up -d

# Vérifier que tous les conteneurs sont démarrés
docker-compose -f docker-compose-cluster.yml ps
```

**Sortie attendue** :
```
NAME      SERVICE   STATUS              PORTS
es01      es01      running (healthy)   0.0.0.0:9200->9200/tcp, 0.0.0.0:9300->9300/tcp
es02      es02      running (healthy)   0.0.0.0:9201->9200/tcp, 0.0.0.0:9301->9300/tcp
es03      es03      running (healthy)   0.0.0.0:9202->9200/tcp, 0.0.0.0:9302->9300/tcp
kibana    kibana    running (healthy)   0.0.0.0:5601->5601/tcp
minio     minio     running (healthy)   0.0.0.0:9000-9001->9000-9001/tcp
```

**Temps de démarrage** : 2-3 minutes pour que tous les nœuds soient `healthy`.

### Étape 2.2 : Suivre le démarrage

```bash
# Suivre les logs du cluster
docker-compose -f docker-compose-cluster.yml logs -f

# Suivre uniquement es01
docker-compose -f docker-compose-cluster.yml logs -f es01
```

**Attendez les messages** :
```
es01 | "message":"started"
es02 | "message":"started"
es03 | "message":"started"
kibana | "message":"http server running"
```

### Étape 2.3 : Vérifier la formation du cluster

```bash
# Vérifier la santé du cluster
curl -X GET "localhost:9200/_cluster/health?pretty"
```

**Résultat attendu** :
```json
{
  "cluster_name" : "es-cluster-tp3",
  "status" : "green",
  "timed_out" : false,
  "number_of_nodes" : 3,
  "number_of_data_nodes" : 3,
  "active_primary_shards" : 0,
  "active_shards" : 0,
  "relocating_shards" : 0,
  "initializing_shards" : 0,
  "unassigned_shards" : 0,
  "delayed_unassigned_shards" : 0,
  "number_of_pending_tasks" : 0,
  "number_of_in_flight_fetch" : 0,
  "task_max_waiting_in_queue_millis" : 0,
  "active_shards_percent_as_number" : 100.0
}
```

**Points à vérifier** :
- `status: green` (tous les shards sont alloués)
- `number_of_nodes: 3`
- `number_of_data_nodes: 3`

---

## Partie 3 : Explorer le cluster

### Étape 3.1 : Lister les nœuds

```bash
curl -X GET "localhost:9200/_cat/nodes?v&h=name,ip,heap.percent,ram.percent,cpu,load_1m,role,master"
```

**Résultat attendu** :
```
name ip         heap.percent ram.percent cpu load_1m role  master
es01 172.18.0.2 15           45          2   0.50    dim   *
es02 172.18.0.3 12           42          1   0.45    di    -
es03 172.18.0.4 10           40          1   0.43    di    -
```

**Légende** :
- `dim` : data, ingest, master
- `di` : data, ingest
- `*` : master élu (actuellement es01)
- `-` : pas master

**Exercice 3.1.1** : Quelle est l'adresse IP de chaque nœud dans le network Docker ?

### Étape 3.2 : Détails des nœuds

```bash
curl -X GET "localhost:9200/_nodes?pretty&filter_path=nodes.*.name,nodes.*.roles,nodes.*.version,nodes.*.os,nodes.*.jvm.mem"
```

**Exercice 3.2.1** : Quelle version de Java est utilisée par les nœuds ?

### Étape 3.3 : État du cluster

```bash
curl -X GET "localhost:9200/_cluster/state?pretty&filter_path=cluster_name,master_node,nodes.*.name"
```

**Résultat** :
```json
{
  "cluster_name" : "es-cluster-tp3",
  "master_node" : "abc123xyz",
  "nodes" : {
    "abc123xyz" : { "name" : "es01" },
    "def456uvw" : { "name" : "es02" },
    "ghi789rst" : { "name" : "es03" }
  }
}
```

**Exercice 3.3.1** : Notez l'ID du master node actuel.

---

## Partie 4 : Gestion des shards et replicas

### Étape 4.1 : Créer un index avec replicas

```json
PUT /test-cluster
{
  "settings": {
    "number_of_shards": 3,
    "number_of_replicas": 2
  },
  "mappings": {
    "properties": {
      "message": { "type": "text" },
      "timestamp": { "type": "date" }
    }
  }
}
```

**Configuration** :
- **3 shards primaires** (P0, P1, P2)
- **2 replicas par shard** (R0, R1)
- **Total shards** : 3 primaires + 6 replicas = 9 shards

### Étape 4.2 : Visualiser l'allocation des shards

```bash
curl -X GET "localhost:9200/_cat/shards/test-cluster?v&h=index,shard,prirep,state,node"
```

**Résultat attendu** :
```
index        shard prirep state   node
test-cluster 0     p      STARTED es01
test-cluster 0     r      STARTED es02
test-cluster 0     r      STARTED es03
test-cluster 1     p      STARTED es02
test-cluster 1     r      STARTED es01
test-cluster 1     r      STARTED es03
test-cluster 2     p      STARTED es03
test-cluster 2     r      STARTED es01
test-cluster 2     r      STARTED es02
```

**Observations** :
- Chaque shard primaire (p) a 2 replicas (r)
- Les shards sont distribués équitablement sur les 3 nœuds
- Chaque nœud a 3 shards (1 primaire + 2 replicas)

**Exercice 4.2.1** : Dessinez un schéma montrant la distribution des shards sur les nœuds.

### Étape 4.3 : Indexer des documents

```bash
# Indexer 1000 documents
for i in {1..1000}; do
  curl -X POST "localhost:9200/test-cluster/_doc" -H 'Content-Type: application/json' -d "{\"message\":\"Test $i\",\"timestamp\":\"2026-06-14T10:00:00\"}" > /dev/null 2>&1
done

# Vérifier le nombre de documents
curl -X GET "localhost:9200/test-cluster/_count"
```

**Résultat attendu** : `{"count": 1000}`

### Étape 4.4 : Statistiques par shard

```bash
curl -X GET "localhost:9200/_cat/shards/test-cluster?v&h=index,shard,prirep,docs,store,node"
```

**Résultat** :
```
index        shard prirep docs store node
test-cluster 0     p      334  45kb es01
test-cluster 0     r      334  45kb es02
test-cluster 0     r      334  45kb es03
test-cluster 1     p      333  44kb es02
test-cluster 1     r      333  44kb es01
test-cluster 1     r      333  44kb es03
test-cluster 2     p      333  44kb es03
test-cluster 2     r      333  44kb es01
test-cluster 2     r      333  44kb es02
```

**Exercice 4.4.1** : Combien de documents sont stockés sur chaque nœud ?

**Réponse attendue** : ~1000 docs sur chaque nœud (334+333+333 ≈ 1000)

---

## Partie 5 : Test de résilience (failover)

### Étape 5.1 : Simuler une panne de nœud

**Arrêter es03** :

```bash
docker stop es03
```

**Attendre 10-15 secondes**, puis vérifier la santé :

```bash
curl -X GET "localhost:9200/_cluster/health?pretty"
```

**Résultat attendu** :
```json
{
  "cluster_name" : "es-cluster-tp3",
  "status" : "yellow",
  "number_of_nodes" : 2,
  "number_of_data_nodes" : 2,
  "active_primary_shards" : 3,
  "active_shards" : 6,
  "relocating_shards" : 0,
  "initializing_shards" : 0,
  "unassigned_shards" : 3
}
```

**Analyse** :
- `status: yellow` (tous les primaires alloués, mais manque des replicas)
- `number_of_nodes: 2` (es03 est down)
- `active_shards: 6` (3 primaires + 3 replicas sur es01 et es02)
- `unassigned_shards: 3` (les replicas qui étaient sur es03)

### Étape 5.2 : Vérifier que les données sont accessibles

```bash
curl -X GET "localhost:9200/test-cluster/_count"
```

**Résultat** : `{"count": 1000}`

**Conclusion** : Même avec un nœud down, les données restent accessibles car chaque primaire a au moins 1 replica sur un autre nœud.

### Étape 5.3 : Redémarrer le nœud

```bash
docker start es03
```

**Attendre 20-30 secondes** pour que le nœud rejoigne le cluster et récupère ses shards.

```bash
curl -X GET "localhost:9200/_cluster/health?pretty"
```

**Résultat attendu** : `status: green`

### Étape 5.4 : Observer le rééquilibrage (rebalancing)

```bash
# Pendant le redémarrage, observer les shards
watch -n 2 'curl -s "localhost:9200/_cat/shards/test-cluster?v&h=index,shard,prirep,state,node"'
```

**États observés** :
1. `INITIALIZING` : shard en cours de copie
2. `RELOCATING` : shard en cours de déplacement
3. `STARTED` : shard actif

**Exercice 5.4.1** : Combien de temps faut-il pour que le cluster redevienne `green` ?

---

## Partie 6 : Allocation et routing des shards

### Étape 6.1 : Exclure un nœud de l'allocation

**Cas d'usage** : Maintenance planifiée d'un nœud.

```json
PUT /_cluster/settings
{
  "transient": {
    "cluster.routing.allocation.exclude._name": "es03"
  }
}
```

**Observer le rééquilibrage** :

```bash
curl -X GET "localhost:9200/_cat/shards/test-cluster?v&h=index,shard,prirep,state,node"
```

**Résultat** : Tous les shards de es03 sont déplacés vers es01 et es02.

### Étape 6.2 : Réactiver l'allocation sur es03

```json
PUT /_cluster/settings
{
  "transient": {
    "cluster.routing.allocation.exclude._name": null
  }
}
```

Les shards vont se rééquilibrer automatiquement.

### Étape 6.3 : Désactiver temporairement l'allocation

**Avant un rolling restart** :

```json
PUT /_cluster/settings
{
  "transient": {
    "cluster.routing.allocation.enable": "primaries"
  }
}
```

**Options** :
- `all` : alloue primaires et replicas (défaut)
- `primaries` : alloue uniquement les primaires
- `new_primaries` : uniquement pour les nouveaux index
- `none` : désactive toute allocation

**Réactiver** :

```json
PUT /_cluster/settings
{
  "transient": {
    "cluster.routing.allocation.enable": "all"
  }
}
```

---

## Partie 7 : Snapshot et Restore

### Étape 7.1 : Configurer le repository snapshot

**Accéder à MinIO** : http://localhost:9001
- **User** : `minioadmin`
- **Password** : `minioadmin123`

**Créer un bucket** :
1. Cliquer sur **Buckets** → **Create Bucket**
2. Nom : `elasticsearch-snapshots`
3. Cliquer sur **Create Bucket**

### Étape 7.2 : Créer un snapshot repository dans Elasticsearch

```json
PUT /_snapshot/minio_backup
{
  "type": "s3",
  "settings": {
    "bucket": "elasticsearch-snapshots",
    "endpoint": "http://minio:9000",
    "protocol": "http",
    "access_key": "minioadmin",
    "secret_key": "minioadmin123",
    "path_style_access": true
  }
}
```

**Note** : Si l'API S3 n'est pas disponible, utilisez le repository `fs` (filesystem) :

```json
PUT /_snapshot/fs_backup
{
  "type": "fs",
  "settings": {
    "location": "/usr/share/elasticsearch/backup"
  }
}
```

**Vérifier le repository** :

```bash
curl -X GET "localhost:9200/_snapshot/fs_backup?pretty"
```

### Étape 7.3 : Créer un snapshot

```json
PUT /_snapshot/fs_backup/snapshot_1
{
  "indices": "test-cluster",
  "ignore_unavailable": true,
  "include_global_state": false
}
```

**Suivre la progression** :

```bash
curl -X GET "localhost:9200/_snapshot/fs_backup/snapshot_1/_status?pretty"
```

**Attendre que** `state: "SUCCESS"`.

### Étape 7.4 : Lister les snapshots

```bash
curl -X GET "localhost:9200/_snapshot/fs_backup/_all?pretty"
```

### Étape 7.5 : Supprimer l'index et le restaurer

**Supprimer l'index** :

```bash
curl -X DELETE "localhost:9200/test-cluster"
```

**Vérifier** :

```bash
curl -X GET "localhost:9200/_cat/indices?v"
# test-cluster ne doit plus apparaître
```

**Restaurer depuis le snapshot** :

```json
POST /_snapshot/fs_backup/snapshot_1/_restore
{
  "indices": "test-cluster",
  "ignore_unavailable": true,
  "include_global_state": false
}
```

**Suivre la restauration** :

```bash
curl -X GET "localhost:9200/test-cluster/_recovery?pretty"
```

**Vérifier les données** :

```bash
curl -X GET "localhost:9200/test-cluster/_count"
# Résultat attendu: {"count": 1000}
```

**Exercice 7.5.1** : Créer un snapshot automatique toutes les heures avec Snapshot Lifecycle Management (SLM).

---

## Partie 8 : Rolling Restart

**Cas d'usage** : Mise à jour de configuration sans interruption de service.

### Étape 8.1 : Préparer le cluster

**Désactiver l'allocation des shards** :

```json
PUT /_cluster/settings
{
  "persistent": {
    "cluster.routing.allocation.enable": "primaries"
  }
}
```

### Étape 8.2 : Redémarrer es03

```bash
docker restart es03
```

**Attendre** que es03 rejoigne le cluster :

```bash
curl -X GET "localhost:9200/_cat/nodes?v"
# es03 doit apparaître
```

### Étape 8.3 : Réactiver l'allocation et attendre le green

```json
PUT /_cluster/settings
{
  "persistent": {
    "cluster.routing.allocation.enable": "all"
  }
}
```

**Attendre** :

```bash
watch -n 2 'curl -s "localhost:9200/_cluster/health" | jq ".status"'
# Attendre "green"
```

### Étape 8.4 : Répéter pour es02 et es01

**Même procédure** :
1. Désactiver allocation (primaries only)
2. Redémarrer le nœud
3. Réactiver allocation
4. Attendre green

**Exercice 8.4.1** : Scripter le rolling restart complet en bash.

---

## Partie 9 : Monitoring du cluster

### Étape 9.1 : Cluster Stats

```bash
curl -X GET "localhost:9200/_cluster/stats?human&pretty"
```

**Informations clés** :
- Nombre total de nœuds
- Nombre d'index, documents, taille totale
- Mémoire JVM utilisée
- Système d'exploitation

### Étape 9.2 : Nodes Stats

```bash
curl -X GET "localhost:9200/_nodes/stats?human&pretty"
```

**Filtrer par métrique** :

```bash
# Stats JVM uniquement
curl -X GET "localhost:9200/_nodes/stats/jvm?human&pretty"

# Stats des thread pools
curl -X GET "localhost:9200/_nodes/stats/thread_pool?pretty"
```

### Étape 9.3 : Pending Tasks

```bash
curl -X GET "localhost:9200/_cluster/pending_tasks?pretty"
```

**Si vide** : Cluster sain, pas de tâches en attente.

### Étape 9.4 : Hot Threads

**Identifier les threads consommant le plus de CPU** :

```bash
curl -X GET "localhost:9200/_nodes/hot_threads"
```

### Étape 9.5 : Task Management API

**Lister les tâches en cours** :

```bash
curl -X GET "localhost:9200/_tasks?detailed=true&actions=*search"
```

**Annuler une tâche** :

```bash
curl -X POST "localhost:9200/_tasks/<task_id>/_cancel"
```

---

## Partie 10 : Optimisations

### Étape 10.1 : Ajuster le refresh_interval

**Pour l'indexation bulk** :

```json
PUT /test-cluster/_settings
{
  "index.refresh_interval": "30s"
}
```

**Après l'indexation** :

```json
PUT /test-cluster/_settings
{
  "index.refresh_interval": "1s"
}
```

### Étape 10.2 : Forcemerge

**Après indexation** :

```bash
POST /test-cluster/_forcemerge?max_num_segments=1
```

**Attention** : Ne jamais forcemerge un index avec écriture active.

### Étape 10.3 : Ajuster le nombre de replicas

**Réduire temporairement** :

```json
PUT /test-cluster/_settings
{
  "index.number_of_replicas": 1
}
```

**Remonter après l'indexation** :

```json
PUT /test-cluster/_settings
{
  "index.number_of_replicas": 2
}
```

### Étape 10.4 : Circuit Breakers

**Afficher les circuit breakers** :

```bash
curl -X GET "localhost:9200/_nodes/stats/breaker?pretty"
```

**Ajuster le request breaker** :

```json
PUT /_cluster/settings
{
  "persistent": {
    "indices.breaker.request.limit": "50%"
  }
}
```

---

## Partie 11 : Scénarios avancés

### Exercice 11.1 : Split Brain Prevention

**Question** : Avec 3 nœuds master-eligible, combien faut-il de votes pour élire un master ?

**Réponse** : Quorum = (n / 2) + 1 = (3 / 2) + 1 = 2 votes minimum.

**Configuration recommandée** :
- Toujours un **nombre impair** de nœuds master-eligible (3, 5, 7)
- Minimum **3 nœuds** pour éviter le split brain

### Exercice 11.2 : Disk Watermarks

**Vérifier les seuils** :

```bash
curl -X GET "localhost:9200/_cluster/settings?include_defaults=true&pretty&filter_path=**.disk"
```

**Résultat par défaut** :
- `low` : 85% → ralentir l'allocation
- `high` : 90% → bloquer l'allocation
- `flood_stage` : 95% → bloquer les écritures

**Modifier les seuils** :

```json
PUT /_cluster/settings
{
  "persistent": {
    "cluster.routing.allocation.disk.watermark.low": "80%",
    "cluster.routing.allocation.disk.watermark.high": "85%",
    "cluster.routing.allocation.disk.watermark.flood_stage": "90%"
  }
}
```

### Exercice 11.3 : Shard Allocation Awareness

**Configuration pour distribuer les shards sur différentes zones** :

```yaml
# Dans docker-compose.yml
node.attr.zone: zone-a  # pour es01
node.attr.zone: zone-b  # pour es02
node.attr.zone: zone-c  # pour es03
```

**Activer l'awareness** :

```json
PUT /_cluster/settings
{
  "persistent": {
    "cluster.routing.allocation.awareness.attributes": "zone"
  }
}
```

Elasticsearch garantira qu'aucune zone ne contient à la fois un primaire et son replica.

---

## Troubleshooting

### Problème : Cluster status reste yellow

**Diagnostic** :

```bash
curl -X GET "localhost:9200/_cluster/allocation/explain?pretty"
```

**Causes fréquentes** :
1. Pas assez de nœuds pour tous les replicas
2. Shard allocation désactivée
3. Disk watermark dépassé

**Solutions** :
1. Réduire `number_of_replicas`
2. Vérifier `cluster.routing.allocation.enable`
3. Libérer de l'espace disque

### Problème : Nœud ne rejoint pas le cluster

**Vérifier les logs** :

```bash
docker logs es03
```

**Causes** :
- `cluster.name` différent
- `discovery.seed_hosts` incorrect
- Port 9300 (transport) bloqué

### Problème : Out Of Memory (OOM)

**Symptômes** : Nœud crash avec OOM.

**Solutions** :
1. Augmenter le heap : `-Xms4g -Xmx4g`
2. Réduire le nombre de shards par nœud
3. Activer les circuit breakers
4. Optimiser les requêtes (éviter wildcards, deep pagination)

---

## Nettoyage

### Arrêter le cluster

```bash
docker-compose -f docker-compose-cluster.yml down
```

### Supprimer les volumes (données)

```bash
docker-compose -f docker-compose-cluster.yml down -v
```

---

## Critères de validation du TP

- [ ] Cluster 3 nœuds démarré avec status `green`
- [ ] Index créé avec shards et replicas distribués
- [ ] Failover testé : cluster reste accessible avec 1 nœud down
- [ ] Snapshot créé et restauré avec succès
- [ ] Rolling restart exécuté sans interruption
- [ ] Monitoring : comprendre les métriques clés
- [ ] Optimisations : refresh_interval et forcemerge appliqués

---

## Pour aller plus loin

- Configurer la sécurité (TLS, authentification)
- Tester avec 5 nœuds (3 masters + 2 data)
- Mettre en place Cross-Cluster Replication (CCR)
- Configurer Index Lifecycle Management (ILM)
- Déployer sur Kubernetes avec Elastic Cloud on Kubernetes (ECK)

---

## Ressources

- [Cluster Formation](https://www.elastic.co/guide/en/elasticsearch/reference/current/modules-discovery.html)
- [Shard Allocation](https://www.elastic.co/guide/en/elasticsearch/reference/current/modules-cluster.html)
- [Snapshot and Restore](https://www.elastic.co/guide/en/elasticsearch/reference/current/snapshot-restore.html)
- [Rolling Restart](https://www.elastic.co/guide/en/elasticsearch/reference/current/restart-cluster.html)

---

**Bon TP !**

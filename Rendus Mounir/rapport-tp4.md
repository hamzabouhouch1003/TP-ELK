# Rapport TP Logs Elasticsearch et Kibana

**Module** ELK / Elastic Stack 9.4.2  
**Étudiant** Hamza Bouhouch  
**Date** 17 juin 2026

## 1. Contexte et objectifs

Ce travail porte sur l’exploration de trois jeux de données ingérés dans Elasticsearch : un dataset e-commerce `products-csv`, un dataset `api-logs` généré en JSON, et un dataset `nasa-logs` issu de logs HTTP historiques NASA. L’objectif du chapitre est de valider la mise en place du stack ELK, l’ingestion des données, la configuration des data views Kibana et la réalisation d’un dashboard exploitable à partir des index créés par le projet [cite:19].

Le guide de démarrage rapide annonce comme volumétrie attendue environ 100 documents pour `products-csv`, 5000 documents pour `api-logs-*` et 10 000 documents pour `nasa-logs-*` dans la version échantillon du TP [cite:19]. La structure du présent rapport reprend la logique du rapport de découverte fourni, avec un enchaînement par contexte, architecture, datasets, visualisations, points d’attention et analyse critique [cite:119][cite:1].

## 2. Reproductibilité du projet

Le projet est conçu pour être relancé directement par l’enseignant depuis les fichiers fournis. Le quickstart décrit un démarrage par script d’installation ou par lancement manuel avec génération des certificats, téléchargement des datasets, exécution du stack Docker et vérification des index dans Elasticsearch [cite:19].

Dans cette logique, le rapport ne remplace pas l’exécution du projet mais documente les choix effectués et les réglages indispensables pour retrouver l’environnement fonctionnel, notamment côté Kibana. L’enseignant peut donc lancer `docker compose`, accéder à Kibana, ouvrir les data views et retrouver le dashboard dans le contexte prévu par le chapitre [cite:19].

## 3. Architecture et datasets

L’environnement s’appuie sur Elasticsearch, Kibana et Logstash orchestrés via Docker Compose, avec génération de certificats TLS, téléchargement des datasets et ingestion automatisée par les scripts du chapitre [cite:19]. Les fichiers de travail mentionnés dans le guide incluent notamment `download-nasa-logs.sh` pour les logs NASA et `generate-api-logs.py` pour les logs API, ce qui permet de reconstruire les données nécessaires au dashboard [cite:19].

Les datasets explicitement décrits dans le quickstart sont les suivants [cite:19] :

| Dataset | Fichier source | Volume indicatif | Description |
|---|---|---:|---|
| NASA Logs | `apache-nasa-sample.log` | 10 000 lignes | Logs HTTP NASA 1995 [cite:19] |
| API Logs | `api-logs.json` | 5 000 lignes | Logs API REST JSON [cite:19] |
| Products | `products.csv` | 100 lignes | Produits e-commerce [cite:19] |

## 4. Data views et plages de temps

La difficulté principale observée dans ce chapitre concerne la gestion des plages de temps dans Kibana. Les deux datasets orientés logs n’ont pas la même temporalité : `api-logs` se comporte comme un flux récent généré localement pour le TP, tandis que `nasa-logs` repose sur des événements historiques datés de 1995 [cite:19].

Cette différence implique un réglage explicite des filtres temporels afin que le dashboard s’affiche correctement lorsqu’il est rouvert. Sans ce rappel, un enseignant qui relance le projet peut très bien retrouver les index, mais croire à tort que certaines visualisations sont vides alors qu’il s’agit seulement d’un filtre temporel inadapté [cite:19].

### 4.1 Plage de temps pour `api-logs`

Pour `api-logs-*`, la plage de temps recommandée dans Kibana est une plage **relative récente**, par exemple `Last 15 minutes`, `Last 1 hour` ou `Today`, selon le moment où le dataset a été régénéré et réingéré. Cette recommandation est cohérente avec le fait que `api-logs.json` est produit localement par script pour les besoins du chapitre [cite:19].

Si aucun résultat n’apparaît immédiatement après relance du projet, il convient d’élargir temporairement la fenêtre à `Last 24 hours`, puis de revenir à une fenêtre plus courte une fois la présence des données confirmée. Ce réglage est suffisant pour permettre à l’enseignant de rejouer le scénario sans dépendre de captures statiques dans le rapport [cite:19].

### 4.2 Plage de temps pour `nasa-logs`

Pour `nasa-logs-*`, la plage de temps doit être définie en **Absolute**. Le quickstart décrit explicitement le dataset NASA comme un ensemble de logs HTTP historiques de 1995, ce qui impose de cibler cette période dans le time picker de Kibana [cite:19].

La fenêtre à utiliser pour retrouver les visualisations du dashboard est `1995-07-01 00:00:00` à `1995-07-02 00:00:00`. En cas de doute ou d’absence de résultats, une plage élargie `1995-07-01 00:00:00` à `1995-07-03 00:00:00` permet de confirmer que les documents sont bien présents et correctement visualisables [cite:19].

### 4.3 Synthèse des plages à retenir

| Data view Kibana | Champ temps | Plage recommandée | Usage |
|---|---|---|---|
| `api-logs-*` | `@timestamp` | `Last 15 minutes` à `Last 24 hours` | Rejouer les visualisations sur les logs API récents [cite:19] |
| `nasa-logs-*` | `@timestamp` | `1995-07-01 00:00:00` → `1995-07-02 00:00:00` | Retrouver la journée principale des logs NASA [cite:19] |
| `nasa-logs-*` élargi | `@timestamp` | `1995-07-01 00:00:00` → `1995-07-03 00:00:00` | Vérification si les panneaux apparaissent vides [cite:19] |

## 5. Dashboard et visualisations

Le dashboard est pensé pour être rouvert directement dans Kibana après relance du projet. L’organisation retenue suit une structure lisible, cohérente avec les recommandations du sujet de découverte fourni pour d’autres datasets : indicateurs et tendances globales en premier, distributions et détails ensuite [cite:1][cite:119].

Pour `api-logs`, les visualisations attendues sont une courbe du volume de logs dans le temps, une répartition des méthodes HTTP, une répartition des statuts et une vue plus détaillée sur les endpoints selon le mapping réellement disponible. Pour `nasa-logs`, les visualisations les plus pertinentes sont le volume de logs dans le temps, les méthodes HTTP, les codes de réponse, les pages les plus demandées et la taille moyenne des réponses [cite:19].

### 5.1 Visualisations pour `api-logs`

- Volume de logs dans le temps, axe X `@timestamp`, axe Y `Count`.
- Répartition des méthodes HTTP, dimension `http.request.method`, mesure `Count`.
- Répartition des statuts, dimension `http.response.status_code`, mesure `Count`.
- Top endpoints ou URLs, selon les champs effectivement présents dans le mapping de l’index.

### 5.2 Visualisations pour `nasa-logs`

- Volume de logs dans le temps, `@timestamp` + `Count`.
- Méthodes HTTP, `http.request.method` + `Count`.
- Codes de réponse, `http.response.status_code` + `Count`.
- Top pages demandées, `url.original` + `Count`.
- Taille moyenne des réponses, `@timestamp` + `Average(http.response.body.bytes)`.

## 6. Points d’attention pour la relecture

Le point de vigilance principal pour toute relecture du projet est que l’absence apparente de résultats dans Kibana ne signifie pas automatiquement une absence de données dans Elasticsearch. Dans le cas de `nasa-logs`, le dashboard peut sembler vide si le filtre temporel n’est pas replacé sur juillet 1995 après ouverture de Kibana [cite:19].

Un second point d’attention concerne la vérification des index réellement créés par Logstash. Le guide recommande explicitement de contrôler l’état des index avec `_cat/indices` et le nombre de documents avec `_cat/count`, ce qui permet de confirmer rapidement que l’ingestion est correcte avant d’analyser un éventuel problème d’affichage côté Kibana [cite:19].

Enfin, le rapport de découverte utilisé comme modèle montre qu’une bonne restitution ne se limite pas aux captures d’écran. Il est plus utile de documenter les réglages nécessaires à la reproduction du résultat, ce qui justifie ici l’insistance mise sur les data views, les mappings visibles et les plages de temps à appliquer [cite:119][cite:1].

## 7. Analyse critique

Le principal intérêt pédagogique du chapitre est de montrer que la visualisation n’est jamais indépendante de l’ingestion ni du mapping. L’exercice oblige à articuler le projet complet : génération des données, parsing Logstash, création des index, choix du champ temps et configuration du dashboard [cite:19].

La limite principale vient de l’hétérogénéité temporelle des datasets. `api-logs` suit une logique de logs récents alors que `nasa-logs` impose une navigation historique en 1995 ; sans consigne explicite, cette différence peut faire croire à un défaut de dashboard alors qu’il s’agit en réalité d’un comportement normal de Kibana avec un time picker mal positionné [cite:19].

## 8. Conclusion

Le projet peut être relancé et vérifié directement à partir des fichiers fournis, sans dépendre d’artefacts figés dans le rapport. L’élément méthodologique le plus important pour retrouver correctement le dashboard est le réglage des plages de temps : `api-logs` doit être consulté sur une période récente, tandis que `nasa-logs` doit impérativement être affiché sur une plage absolue centrée sur juillet 1995 [cite:19].

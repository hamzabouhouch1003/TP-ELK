# TP Découverte - Astéroïdes NASA

## Contexte

Vous disposez d'un dataset contenant près d'un million d'astéroïdes référencés par la NASA. Ce TP est une synthèse des connaissances acquises durant la semaine : indexation, mapping, requêtes et visualisations.

**Objectif** : Explorer, structurer et analyser ces données astronomiques pour en extraire des informations pertinentes.

---

## Phase 1 : Découverte des données

### 1.1 Exploration initiale

Le fichier `dataset.csv` contient les données brutes. Avant toute indexation, il est crucial de comprendre leur structure.

**Questions à se poser :**
- Combien de lignes contient le dataset ?
- Quelles sont les colonnes disponibles ?
- Quels types de données sont présents (numériques, textuelles, booléennes) ?
- Y a-t-il des valeurs manquantes ou des patterns particuliers ?

**Pistes de réflexion :**
- Utilisez des commandes shell pour inspecter le fichier
- Identifiez les champs qui pourraient nécessiter un traitement particulier
- Repérez les valeurs extrêmes ou inhabituelles

### 1.2 Compréhension métier

Certains champs nécessitent une compréhension du domaine astronomique :

**Champs clés à analyser :**
- `neo` : Near-Earth Object (objet proche de la Terre)
- `pha` : Potentially Hazardous Asteroid (astéroïde potentiellement dangereux)
- `H` : Magnitude absolue (brillance)
- `diameter` : Diamètre en kilomètres
- `class` : Classification orbitale (MBA, APO, AMO, etc.)

**Réflexion :**
- Quelles sont les classes d'astéroïdes les plus représentées ?
- Quelle proportion d'astéroïdes sont potentiellement dangereux ?
- Quelle est la distribution des tailles ?

---

## Phase 2 : Conception du mapping

### 2.1 Analyse des types

Pour chaque champ du dataset, déterminez le type Elasticsearch approprié.

**Considérations :**
- Les identifiants (`id`, `spkid`) : cherchera-t-on dessus ou sont-ils juste des références ?
- Les noms (`full_name`, `name`) : analyse full-text ou recherche exacte ?
- Les booléens (`neo`, `pha`) : comment sont-ils représentés dans le CSV ?
- Les nombres décimaux : quelle précision nécessaire ?
- Les classifications (`class`) : aggregations prévues ?

**Points d'attention :**
- Certains champs peuvent bénéficier d'un mapping multi-fields
- Pensez aux cas d'usage : recherche, tri, agrégation
- Optimisez pour la volumétrie (près d'1 million de documents)

### 2.2 Définition du mapping

Créez un mapping explicite pour l'index `asteroids`.

**Éléments à définir :**
- Types de champs appropriés (keyword, text, float, boolean, etc.)
- Désactivation de l'indexation pour les champs non cherchables
- Configuration des analyzers si nécessaire
- Paramètres d'optimisation (doc_values, norms, index)

**Question stratégique :**
- Faut-il activer `dynamic: false` ou `dynamic: strict` ? Pourquoi ?

---

## Phase 3 : Indexation des données

### 3.1 Préparation des données

Le CSV doit être transformé pour l'ingestion dans Elasticsearch.

**Défis à résoudre :**
- Format des booléens (Y/N vers true/false)
- Gestion des valeurs vides
- Conversion des types numériques
- Format d'entrée pour l'API Bulk

**Approches possibles :**
- Script de transformation (Python, Node.js, etc.)
- Ingest pipeline Elasticsearch
- Logstash avec filtres CSV

### 3.2 Stratégie d'indexation

Avec près d'un million de documents, l'indexation doit être optimisée.

**Paramètres à considérer :**
- Taille des batches bulk (nombre de documents par requête)
- Configuration temporaire de l'index pendant l'indexation
- Monitoring de la progression
- Gestion des erreurs éventuelles

**Optimisations possibles :**
- Modification du `refresh_interval`
- Ajustement du nombre de `replicas`
- Configuration du `translog`

### 3.3 Vérification

Une fois l'indexation terminée, validez le résultat.

**Points de contrôle :**
- Nombre total de documents indexés
- Absence d'erreurs
- Taille de l'index sur disque
- Temps d'indexation
- Structure des documents indexés (vérifier quelques échantillons)

---

## Phase 4 : Requêtes de découverte

### 4.1 Requêtes simples

Commencez par des requêtes basiques pour valider le fonctionnement.

**Exemples de recherches :**
- Retrouver un astéroïde par son nom exact
- Lister les astéroïdes Near-Earth Objects
- Filtrer les astéroïdes potentiellement dangereux
- Chercher les astéroïdes d'une classe spécifique

**Objectif :** Maîtriser les requêtes term, match, bool avec filtres.

### 4.2 Requêtes numériques

Exploitez les données numériques avec des requêtes de plage.

**Cas d'usage :**
- Astéroïdes de plus de 100 km de diamètre
- Objets avec une magnitude absolue spécifique
- Astéroïdes avec une albedo élevée (surface réfléchissante)
- Combinaisons de critères (taille ET dangerosité)

**Défi :** Construire des requêtes multi-critères performantes.

### 4.3 Agrégations statistiques

Utilisez les aggregations pour analyser les tendances.

**Analyses à réaliser :**
- Distribution des classes d'astéroïdes
- Statistiques sur les diamètres (min, max, moyenne, médiane)
- Proportion de NEO et PHA
- Corrélations entre magnitude et diamètre
- Top N des plus gros astéroïdes

**Points techniques :**
- Choix entre metrics et bucket aggregations
- Nested aggregations pour analyses croisées
- Filtrage des résultats d'aggregation

### 4.4 Requêtes avancées

Combinez plusieurs concepts pour des analyses complexes.

**Exemples d'analyses :**
- Astéroïdes dangereux (PHA) de plus de 1 km avec leur distribution par classe
- Corrélation entre albedo et classification
- Comparaison statistique NEO vs non-NEO
- Recherche par patterns de noms
- Analyses temporelles sur les époques orbitales

**Objectif :** Maîtriser les requêtes composites et les aggregations imbriquées.

---

## Phase 5 : Visualisations

### 5.1 Index pattern Kibana

Configurez Kibana pour accéder aux données.

**Étapes :**
- Création de l'index pattern
- Vérification des field types
- Configuration des formats d'affichage
- Définition des champs de temps si applicable

### 5.2 Visualisations basiques

Créez des visualisations pour comprendre les données.

**Visualisations suggérées :**
- Diagramme en secteurs : distribution des classes
- Graphique à barres : top 10 des plus gros astéroïdes
- Métrique : nombre total d'astéroïdes dangereux
- Tableau : liste des NEO les plus grands

**Technique :** Utilisez les aggregations Elasticsearch via l'interface Kibana.

### 5.3 Visualisations avancées

Créez des visualisations plus sophistiquées.

**Idées de visualisations :**
- Histogramme des diamètres avec distribution logarithmique
- Heatmap : corrélation albedo vs magnitude
- Nuage de tags : noms les plus fréquents
- Gauge : pourcentage d'astéroïdes dangereux
- Comparaisons statistiques entre classes

### 5.4 Dashboard de synthèse

Assemblez vos visualisations dans un dashboard cohérent.

**Principes de conception :**
- Organisation logique des informations
- Filtres interactifs pour exploration
- Hiérarchie visuelle (métriques importantes en haut)
- Cohérence des couleurs et styles
- Temps de chargement acceptable

**Dashboard suggéré :**
- Vue d'ensemble : métriques clés (total, NEO, PHA)
- Distribution : classes, tailles, caractéristiques
- Focus : astéroïdes dangereux détaillés
- Exploration : recherche et filtres interactifs

---

## Phase 6 : Analyse et optimisation

### 6.1 Performance des requêtes

Analysez les performances de vos requêtes.

**Outils à utiliser :**
- Profile API pour comprendre l'exécution
- Search slow log pour identifier les requêtes lentes
- Hot threads pour diagnostiquer les goulots

**Questions :**
- Quelles requêtes sont les plus lentes ? Pourquoi ?
- Peut-on améliorer le mapping pour certains cas d'usage ?
- Les aggregations sont-elles optimales ?

### 6.2 Optimisation de l'index

Après la phase de découverte, améliorez votre index.

**Pistes d'optimisation :**
- Forcemerge si l'index est en lecture seule
- Ajustement des settings (refresh_interval, replicas)
- Révision du mapping basée sur les usages réels
- Mise en place d'aliases pour flexibilité

### 6.3 Cas d'usage réels

Imaginez des scénarios d'utilisation concrets.

**Exemples de cas d'usage :**
- Système d'alerte pour nouveaux astéroïdes potentiellement dangereux
- Catalogue de recherche pour astronomes
- Dashboard de surveillance des objets proches
- API de requête pour applications tierces
- Analyses scientifiques automatisées

**Pour chaque cas :**
- Quelles requêtes seraient fréquentes ?
- Quelles optimisations spécifiques appliquer ?
- Quelles garanties de performance nécessaires ?

---

## Livrables attendus

### Documentation technique

Rédigez un document décrivant :
- Le mapping choisi avec justifications
- La stratégie d'indexation adoptée
- Les principales difficultés rencontrées
- Les optimisations appliquées

### Requêtes significatives

Fournissez :
- Au moins 5 requêtes simples commentées
- Au moins 3 aggregations complexes avec interprétation des résultats
- Une requête avancée combinant plusieurs concepts

### Dashboard Kibana

Livrez :
- Un dashboard fonctionnel avec minimum 6 visualisations
- Des filtres interactifs
- Une organisation cohérente et lisible

### Analyse critique

Rédigez une analyse incluant :
- Points forts de votre implémentation
- Limitations identifiées
- Pistes d'amélioration futures
- Leçons apprises

---

## Critères d'évaluation

### Qualité du mapping (30%)
- Pertinence des types choisis
- Optimisations appliquées
- Gestion des cas particuliers
- Documentation et justifications

### Stratégie d'indexation (20%)
- Efficacité du processus
- Gestion des erreurs
- Optimisations mises en place
- Validation des résultats

### Maîtrise des requêtes (25%)
- Diversité des requêtes
- Complexité et pertinence
- Performance
- Interprétation des résultats

### Visualisations (15%)
- Clarté et lisibilité
- Pertinence des choix
- Interactivité
- Design du dashboard

### Documentation et analyse (10%)
- Clarté de la documentation
- Profondeur de l'analyse
- Esprit critique
- Qualité rédactionnelle

---

## Ressources

### Documentation Elasticsearch
- Mapping parameters
- Bulk API
- Query DSL
- Aggregations
- Performance tuning

### Outils suggérés
- Kibana Dev Tools pour les requêtes
- Scripts de transformation (Python, Node.js, etc.)
- Kibana Visualizations et Dashboard
- Elasticsearch APIs (profile, explain)

### Données astronomiques
- Documentation NASA sur les astéroïdes
- Glossaire des termes orbitaux
- Classifications des astéroïdes

---

## Conseils méthodologiques

### Approche itérative
Progressez par étapes, validez chaque phase avant de passer à la suivante.

### Expérimentation
N'hésitez pas à tester différentes approches, comparer les performances, itérer.

### Documentation continue
Documentez vos choix et observations au fur et à mesure, pas seulement à la fin.

### Esprit critique
Questionnez vos décisions, cherchez toujours à comprendre le "pourquoi".

### Collaboration
Discutez avec vos pairs, partagez vos découvertes, challengez-vous mutuellement.

---

Bon travail de découverte et d'analyse.

# TP2 - E-commerce search avec facettes et autocomplete

**Module ELK - ESI 4D (ISITECH)**
Elastic Stack 9.4.2
Durée estimée : 2h30-3h

## Objectifs pédagogiques

À l'issue de ce TP, vous serez capable de :
- Créer un mapping complexe avec plusieurs types de champs et analyzers
- Indexer un large dataset via Bulk API
- Implémenter une recherche full-text multi-champs avec boosting
- Créer des facettes (agrégations) pour filtrer les résultats
- Mettre en place un système d'autocomplete
- Paginer et highlighter les résultats
- Visualiser les données dans Kibana

## Prérequis

- Stack Docker du Chapitre 1 fonctionnelle (Elasticsearch + Kibana)
- Python 3.8+ installé (pour générer le dataset)
- Client REST (curl, Postman, Insomnia, ou Kibana Dev Tools)
- Avoir complété le TP1

## Architecture du projet

Nous allons créer un moteur de recherche e-commerce complet avec :
- **500+ produits** (électronique, vêtements, maison, sports)
- **Recherche full-text** multi-champs (titre, description, marque)
- **Facettes dynamiques** (catégorie, marque, prix, note)
- **Autocomplete** intelligent
- **Pagination** optimisée
- **Highlighting** des termes recherchés

---

## Partie 1 : Setup et indexation (45min)

### 1.1 - Créer l'index avec mapping complet

Supprimez l'index s'il existe déjà :

```bash
DELETE /ecommerce-products
```

Créez l'index avec le mapping suivant :

```json
PUT /ecommerce-products
{
  "settings": {
    "number_of_shards": 1,
    "number_of_replicas": 0,
    "analysis": {
      "analyzer": {
        "autocomplete_analyzer": {
          "type": "custom",
          "tokenizer": "standard",
          "filter": ["lowercase", "autocomplete_filter"]
        },
        "autocomplete_search_analyzer": {
          "type": "custom",
          "tokenizer": "standard",
          "filter": ["lowercase"]
        }
      },
      "filter": {
        "autocomplete_filter": {
          "type": "edge_ngram",
          "min_gram": 2,
          "max_gram": 15
        }
      }
    }
  },
  "mappings": {
    "properties": {
      "product_id": {
        "type": "keyword"
      },
      "title": {
        "type": "text",
        "analyzer": "standard",
        "fields": {
          "keyword": {
            "type": "keyword"
          },
          "autocomplete": {
            "type": "text",
            "analyzer": "autocomplete_analyzer",
            "search_analyzer": "autocomplete_search_analyzer"
          }
        }
      },
      "description": {
        "type": "text",
        "analyzer": "standard"
      },
      "brand": {
        "type": "keyword",
        "fields": {
          "text": {
            "type": "text"
          }
        }
      },
      "category": {
        "type": "keyword"
      },
      "subcategory": {
        "type": "keyword"
      },
      "price": {
        "type": "float"
      },
      "currency": {
        "type": "keyword"
      },
      "stock": {
        "type": "integer"
      },
      "rating": {
        "type": "half_float"
      },
      "reviews_count": {
        "type": "integer"
      },
      "tags": {
        "type": "keyword"
      },
      "colors": {
        "type": "keyword"
      },
      "sizes": {
        "type": "keyword"
      },
      "weight_kg": {
        "type": "float"
      },
      "created_at": {
        "type": "date",
        "format": "strict_date_optional_time||epoch_millis"
      },
      "updated_at": {
        "type": "date",
        "format": "strict_date_optional_time||epoch_millis"
      },
      "is_available": {
        "type": "boolean"
      },
      "discount_percent": {
        "type": "byte"
      },
      "suggest": {
        "type": "completion",
        "analyzer": "simple"
      }
    }
  }
}
```

**Points clés du mapping :**
- `title` : multi-field (text standard + keyword + autocomplete edge n-grams)
- `brand` : keyword pour facettes + text pour recherche
- `price`, `rating` : types numériques pour agrégations
- `suggest` : completion field pour autocomplete
- Custom analyzer `autocomplete_analyzer` avec edge n-grams (2-15 chars)

Vérifiez la création :

```bash
GET /ecommerce-products/_mapping
```

### 1.2 - Générer le dataset de produits

Téléchargez le script Python fourni (`tp2-dataset.py`) ou créez-le avec le code fourni.

Installez les dépendances Python si nécessaire :

```bash
pip install faker requests
```

Exécutez le script :

```bash
python3 tp2-dataset.py
```

Le script va :
1. Générer 500+ produits avec données réalistes (Faker)
2. Les indexer via Bulk API
3. Afficher un résumé de l'indexation

**Vérifiez l'indexation :**

```bash
GET /ecommerce-products/_count
```

Résultat attendu : `{"count": 500}` (ou plus)

Affichez quelques documents :

```bash
GET /ecommerce-products/_search
{
  "size": 3,
  "query": {
    "match_all": {}
  }
}
```

### 1.3 - Vérification des données

**Statistiques globales :**

```json
GET /ecommerce-products/_search
{
  "size": 0,
  "aggs": {
    "categories": {
      "terms": {
        "field": "category",
        "size": 10
      }
    },
    "brands": {
      "cardinality": {
        "field": "brand"
      }
    },
    "price_stats": {
      "stats": {
        "field": "price"
      }
    },
    "avg_rating": {
      "avg": {
        "field": "rating"
      }
    }
  }
}
```

**Questions à valider :**
- Combien de catégories différentes ?
- Combien de marques uniques ?
- Prix min/max/moyen ?
- Note moyenne ?

---

## Partie 2 : Recherche full-text (30min)

### 2.1 - Multi-match simple

Recherchez "smartphone samsung" :

```json
GET /ecommerce-products/_search
{
  "query": {
    "multi_match": {
      "query": "smartphone samsung",
      "fields": ["title", "description", "brand.text"]
    }
  }
}
```

**Analysez les résultats :**
- Combien de hits ?
- Quel est le score du premier résultat ?
- Les termes "smartphone" ET "samsung" sont-ils présents ?

### 2.2 - Boosting pour prioriser les champs

Boostez le titre (×3) et la marque (×2) :

```json
GET /ecommerce-products/_search
{
  "query": {
    "multi_match": {
      "query": "laptop dell",
      "fields": ["title^3", "description", "brand.text^2"],
      "type": "best_fields"
    }
  },
  "size": 5
}
```

**Comparez avec et sans boosting :**
- Les résultats avec "dell" dans le titre sont-ils mieux classés ?
- Testez avec `type: "most_fields"` — quelle différence ?

### 2.3 - Fuzziness pour tolérer les typos

Recherchez avec une faute de frappe "samsng" :

```json
GET /ecommerce-products/_search
{
  "query": {
    "multi_match": {
      "query": "samsng",
      "fields": ["title^3", "brand.text^2"],
      "fuzziness": "AUTO"
    }
  }
}
```

**Testez différentes typos :**
- "nikie" → doit trouver "Nike"
- "eletronics" → doit trouver "Electronics"

### 2.4 - Explain API pour comprendre le scoring

Prenez l'ID d'un document retourné et analysez son score :

```json
GET /ecommerce-products/_explain/<DOC_ID>
{
  "query": {
    "multi_match": {
      "query": "laptop",
      "fields": ["title^3", "description"]
    }
  }
}
```

**Questions :**
- Quel est le TF (term frequency) de "laptop" dans le titre ?
- Quel est l'IDF (inverse document frequency) ?
- Comment le boost ×3 affecte-t-il le score final ?

---

## Partie 3 : Facettes et filtres (40min)

### 3.1 - Facettes de catégories

Combinez recherche + agrégation pour obtenir les catégories avec compteurs :

```json
GET /ecommerce-products/_search
{
  "query": {
    "multi_match": {
      "query": "watch",
      "fields": ["title^3", "description"]
    }
  },
  "size": 5,
  "aggs": {
    "categories": {
      "terms": {
        "field": "category",
        "size": 10
      }
    }
  }
}
```

**Résultat attendu :**
- Liste des produits correspondant à "watch"
- Buckets avec catégories : `Electronics (42), Fashion (18), Sports (5)`, etc.

### 3.2 - Facettes de marques

Ajoutez une facette de marques :

```json
GET /ecommerce-products/_search
{
  "query": {
    "match": {
      "category": "Electronics"
    }
  },
  "size": 0,
  "aggs": {
    "brands": {
      "terms": {
        "field": "brand",
        "size": 15,
        "order": {
          "_count": "desc"
        }
      }
    }
  }
}
```

**Questions :**
- Quelle est la marque la plus représentée dans "Electronics" ?
- Combien de produits pour chaque marque ?

### 3.3 - Facettes de prix (range aggregation)

Créez des tranches de prix :

```json
GET /ecommerce-products/_search
{
  "size": 0,
  "aggs": {
    "price_ranges": {
      "range": {
        "field": "price",
        "ranges": [
          { "to": 50 },
          { "from": 50, "to": 100 },
          { "from": 100, "to": 200 },
          { "from": 200, "to": 500 },
          { "from": 500 }
        ]
      }
    }
  }
}
```

**Personnalisez les tranches :**
- Adaptez les ranges selon les prix de votre dataset
- Ajoutez une clé `key` pour nommer chaque tranche : `"key": "Budget"`, `"key": "Premium"`, etc.

### 3.4 - Histogram de ratings

Créez un histogramme des notes par tranche de 0.5 :

```json
GET /ecommerce-products/_search
{
  "size": 0,
  "aggs": {
    "rating_distribution": {
      "histogram": {
        "field": "rating",
        "interval": 0.5,
        "min_doc_count": 1
      }
    }
  }
}
```

**Visualisez la distribution :**
- Combien de produits ont une note entre 4.0 et 4.5 ?
- Y a-t-il des produits avec note < 2.0 ?

### 3.5 - Combiner recherche + filtres + facettes

Recherche "laptop" + filtre prix 200-800€ + facettes :

```json
GET /ecommerce-products/_search
{
  "query": {
    "bool": {
      "must": [
        {
          "multi_match": {
            "query": "laptop",
            "fields": ["title^3", "description"]
          }
        }
      ],
      "filter": [
        {
          "range": {
            "price": {
              "gte": 200,
              "lte": 800
            }
          }
        },
        {
          "term": {
            "is_available": true
          }
        }
      ]
    }
  },
  "size": 10,
  "aggs": {
    "brands": {
      "terms": {
        "field": "brand",
        "size": 10
      }
    },
    "price_stats": {
      "stats": {
        "field": "price"
      }
    },
    "avg_rating": {
      "avg": {
        "field": "rating"
      }
    }
  }
}
```

**Testez différents scénarios :**
- Filtre catégorie "Electronics" + prix < 100€
- Filtre marque "Nike" + rating ≥ 4.0
- Recherche "wireless" + stock > 10

---

## Partie 4 : Autocomplete (30min)

### 4.1 - Autocomplete avec completion suggester

Testez le completion suggester sur le champ `suggest` :

```json
GET /ecommerce-products/_search
{
  "suggest": {
    "product-suggest": {
      "prefix": "sam",
      "completion": {
        "field": "suggest",
        "size": 5,
        "skip_duplicates": true
      }
    }
  }
}
```

**Testez différents prefixes :**
- "lap" → doit suggérer "laptop", etc.
- "ni" → doit suggérer les produits Nike
- "wir" → wireless...

**Note :** Le script Python doit avoir populé le champ `suggest` avec les titres des produits.

### 4.2 - Search-as-you-type avec edge n-grams

Utilisez le champ `title.autocomplete` créé avec edge n-grams :

```json
GET /ecommerce-products/_search
{
  "query": {
    "match": {
      "title.autocomplete": "smart"
    }
  },
  "size": 5,
  "_source": ["title", "brand", "price"]
}
```

**Testez des prefixes courts :**
- "sm" → doit matcher "smartphone", "smart watch", etc.
- "lap" → "laptop"
- "wire" → "wireless"

**Comparez avec une recherche standard sur `title` :**

```json
GET /ecommerce-products/_search
{
  "query": {
    "match": {
      "title": "smart"
    }
  }
}
```

**Question :** Quelle est la différence de résultats entre `title` et `title.autocomplete` pour un prefix partiel ?

### 4.3 - Autocomplete combiné (edge n-grams + completion)

Créez une requête hybride qui combine les deux approches :

```json
GET /ecommerce-products/_search
{
  "query": {
    "match": {
      "title.autocomplete": "lap"
    }
  },
  "suggest": {
    "title-suggest": {
      "prefix": "lap",
      "completion": {
        "field": "suggest",
        "size": 3
      }
    }
  },
  "size": 5
}
```

**Avantages :**
- Edge n-grams : meilleure précision, scoring BM25
- Completion : très rapide, optimisé en mémoire

---

## Partie 5 : Pagination et highlighting (20min)

### 5.1 - Pagination avec from/size

Récupérez la première page (10 résultats) :

```json
GET /ecommerce-products/_search
{
  "query": {
    "match": {
      "category": "Electronics"
    }
  },
  "size": 10,
  "from": 0,
  "sort": [
    { "rating": "desc" },
    { "reviews_count": "desc" }
  ]
}
```

Récupérez la page 2 (résultats 11-20) :

```json
GET /ecommerce-products/_search
{
  "query": {
    "match": {
      "category": "Electronics"
    }
  },
  "size": 10,
  "from": 10,
  "sort": [
    { "rating": "desc" },
    { "reviews_count": "desc" }
  ]
}
```

**Limite :** `from + size ≤ 10000` par défaut.

### 5.2 - Pagination avec search_after (recommandé)

**Première requête :**

```json
GET /ecommerce-products/_search
{
  "query": {
    "match": {
      "category": "Electronics"
    }
  },
  "size": 10,
  "sort": [
    { "rating": "desc" },
    { "_id": "asc" }
  ]
}
```

Notez le `sort` du dernier document retourné, par exemple : `[4.5, "prod_123"]`

**Requête suivante (page 2) :**

```json
GET /ecommerce-products/_search
{
  "query": {
    "match": {
      "category": "Electronics"
    }
  },
  "size": 10,
  "sort": [
    { "rating": "desc" },
    { "_id": "asc" }
  ],
  "search_after": [4.5, "prod_123"]
}
```

**Avantages de search_after :**
- Pas de limite 10000
- Performance constante même pour deep pagination
- Utilisé pour "infinite scroll"

### 5.3 - Highlighting des résultats

Ajoutez le highlighting sur les champs recherchés :

```json
GET /ecommerce-products/_search
{
  "query": {
    "multi_match": {
      "query": "wireless headphones",
      "fields": ["title^3", "description"]
    }
  },
  "highlight": {
    "fields": {
      "title": {},
      "description": {
        "fragment_size": 150,
        "number_of_fragments": 1
      }
    },
    "pre_tags": ["<strong>"],
    "post_tags": ["</strong>"]
  },
  "size": 5
}
```

**Résultat attendu :**
- Les termes "wireless" et "headphones" sont entourés de `<strong>...</strong>`
- Utile pour afficher les snippets dans une UI

**Personnalisez le highlighting :**
- Changez les tags : `<mark class="highlight">`, `</mark>`
- Testez `fragment_size: 100` vs `300`
- Testez `number_of_fragments: 3`

### 5.4 - Tri multi-critères

Triez par pertinence, puis par note, puis par nombre de reviews :

```json
GET /ecommerce-products/_search
{
  "query": {
    "multi_match": {
      "query": "laptop",
      "fields": ["title^3", "description"]
    }
  },
  "sort": [
    "_score",
    { "rating": "desc" },
    { "reviews_count": "desc" }
  ],
  "size": 10
}
```

**Testez différents tris :**
- Prix croissant : `{ "price": "asc" }`
- Nouveautés : `{ "created_at": "desc" }`
- Popularité : `{ "reviews_count": "desc" }`

---

## Partie 6 : Visualisation Kibana (30min)

### 6.1 - Créer un Data View

1. Ouvrez Kibana : [http://localhost:5601](http://localhost:5601)
2. Menu **☰** → **Stack Management** → **Data Views**
3. Cliquez **Create data view**
   - Name : `E-commerce Products`
   - Index pattern : `ecommerce-products`
   - Timestamp field : `created_at`
4. Cliquez **Create data view**

### 6.2 - Explorer les données dans Discover

1. Menu **☰** → **Discover**
2. Sélectionnez le data view **E-commerce Products**
3. Ajoutez les champs dans la table :
   - `title`, `brand`, `category`, `price`, `rating`, `stock`
4. **Recherchez** "laptop" dans la barre de recherche (KQL)
5. **Filtrez** :
   - Catégorie = "Electronics"
   - Prix entre 200 et 1000
   - Note ≥ 4.0

### 6.3 - Créer un Dashboard e-commerce

1. Menu **☰** → **Dashboards** → **Create dashboard**
2. Cliquez **Create visualization**

**Visualisation 1 : Top 10 produits par nombre de reviews**
- Type : **Bar vertical**
- Axis :
  - X-axis : Top values of `title.keyword` (size: 10)
  - Y-axis : Sum of `reviews_count`
- Sauvegardez "Top Products by Reviews"

**Visualisation 2 : Répartition par catégorie**
- Type : **Pie chart**
- Slice by : Terms of `category`
- Metric : Count
- Sauvegardez "Products by Category"

**Visualisation 3 : Distribution des prix**
- Type : **Histogram**
- X-axis : Histogram of `price` (interval: 50)
- Y-axis : Count
- Sauvegardez "Price Distribution"

**Visualisation 4 : Évolution des produits dans le temps**
- Type : **Area chart**
- X-axis : Date histogram of `created_at` (interval: Daily)
- Y-axis : Count
- Sauvegardez "Products Over Time"

**Visualisation 5 : Moyenne des notes par catégorie**
- Type : **Bar horizontal**
- X-axis : Average of `rating`
- Y-axis : Terms of `category`
- Sauvegardez "Avg Rating by Category"

**Visualisation 6 : Top marques**
- Type : **Tag cloud**
- Tags : Terms of `brand` (size: 20)
- Sauvegardez "Top Brands"

### 6.4 - Configurer des filtres interactifs

1. Dans le dashboard, cliquez **Add filter**
2. Créez des filtres :
   - Catégorie (dropdown)
   - Tranche de prix (range slider si disponible en plugin)
   - Disponibilité (`is_available: true`)
3. Testez les interactions : cliquer sur une slice du pie chart filtre les autres viz

### 6.5 - Sauvegarder le dashboard

1. Cliquez **Save**
2. Nom : `E-commerce Analytics`
3. Description : `Dashboard TP2 - Analyse du catalogue produits`
4. Cliquez **Save**

### 6.6 - (Bonus) Créer des alertes

Si vous avez le temps, créez une alerte pour être notifié si :
- Un produit passe en rupture de stock (`stock = 0`)
- Un nouveau produit avec note < 2.0 est indexé

---

## Partie 7 : Aller plus loin (optionnel)

### 7.1 - Synonyms

Ajoutez un fichier de synonymes pour améliorer la recherche :

```bash
# Dans le container Elasticsearch
echo "laptop,notebook,portable" > /usr/share/elasticsearch/config/synonyms.txt
echo "smartphone,mobile,phone" >> /usr/share/elasticsearch/config/synonyms.txt
echo "headphones,earphones,headset" >> /usr/share/elasticsearch/config/synonyms.txt
```

Recréez l'index avec un analyzer utilisant le filtre `synonym` :

```json
PUT /ecommerce-products-v2
{
  "settings": {
    "analysis": {
      "filter": {
        "synonyms_filter": {
          "type": "synonym",
          "synonyms_path": "synonyms.txt"
        }
      },
      "analyzer": {
        "synonym_analyzer": {
          "tokenizer": "standard",
          "filter": ["lowercase", "synonyms_filter"]
        }
      }
    }
  },
  "mappings": {
    "properties": {
      "title": {
        "type": "text",
        "analyzer": "synonym_analyzer"
      }
      // ... autres champs
    }
  }
}
```

Reindexez les données (voir section Reindex dans les slides).

Testez : rechercher "notebook" doit retourner les produits "laptop".

### 7.2 - Function Score pour booster les produits populaires

Boostez les produits avec plus de reviews :

```json
GET /ecommerce-products/_search
{
  "query": {
    "function_score": {
      "query": {
        "multi_match": {
          "query": "headphones",
          "fields": ["title^3", "description"]
        }
      },
      "functions": [
        {
          "field_value_factor": {
            "field": "reviews_count",
            "factor": 0.1,
            "modifier": "log1p",
            "missing": 1
          }
        },
        {
          "filter": {
            "range": {
              "rating": {
                "gte": 4.5
              }
            }
          },
          "weight": 2
        }
      ],
      "score_mode": "sum",
      "boost_mode": "multiply"
    }
  }
}
```

### 7.3 - Percolate Query (reverse search)

Créez des "alertes" produits : un utilisateur définit une recherche sauvegardée et est notifié quand un nouveau produit match.

Voir documentation : [Percolate Query](https://www.elastic.co/guide/en/elasticsearch/reference/current/query-dsl-percolate-query.html)

### 7.4 - Géolocalisation (si produits avec coordonnées)

Si vous ajoutez un champ `location` (geo_point) aux produits (ex: lieu du vendeur), vous pouvez :
- Rechercher les produits dans un rayon de 10km
- Trier par distance
- Agréger par zone géographique (geohash_grid)

---

## Troubleshooting

### Problème 1 : Script Python échoue à se connecter

**Erreur :** `requests.exceptions.ConnectionError`

**Solution :**
- Vérifiez qu'Elasticsearch est démarré : `curl http://localhost:9200`
- Si Docker : vérifiez les ports exposés dans `docker-compose.yml`
- Si macOS/Windows : utilisez `http://localhost:9200` (pas `http://es01:9200`)

### Problème 2 : Autocomplete ne fonctionne pas

**Cause probable :** Le champ `suggest` n'est pas peuplé.

**Solution :** Vérifiez que le script Python ajoute bien :

```python
"suggest": {
    "input": [product["title"]],
    "weight": product.get("reviews_count", 1)
}
```

### Problème 3 : Trop de résultats dans les facettes

**Solution :** Augmentez le paramètre `size` de l'agrégation :

```json
"aggs": {
  "brands": {
    "terms": {
      "field": "brand",
      "size": 50  // au lieu de 10
    }
  }
}
```

### Problème 4 : Pas de highlighting

**Cause :** Le champ n'est pas de type `text` ou n'a pas `store: true`.

**Solution :** Les champs `text` avec analyzer standard supportent le highlighting par défaut. Assurez-vous que `title` et `description` sont de type `text`.

### Problème 5 : Erreur "Result window too large"

**Erreur :** `Result window is too large, from + size must be less than or equal to: [10000]`

**Solution :** Utilisez `search_after` au lieu de `from/size` pour la deep pagination.

---

## Livrables attendus

À la fin du TP, vous devriez avoir :

1. ✅ Index `ecommerce-products` avec 500+ documents
2. ✅ Requêtes de recherche full-text avec boosting et fuzziness
3. ✅ Facettes multi-critères (catégorie, marque, prix, rating)
4. ✅ Autocomplete fonctionnel (completion + edge n-grams)
5. ✅ Pagination avec `search_after`
6. ✅ Highlighting des termes recherchés
7. ✅ Dashboard Kibana avec 5-6 visualisations

**Bonus :**
- Synonymes configurés
- Function score pour booster les produits populaires
- Alertes Kibana sur ruptures de stock

---

## Questions de réflexion

1. **Performance :** Pourquoi `search_after` est-il plus performant que `from/size` pour paginer 10 000 résultats ?

2. **Relevance :** Comment ajusteriez-vous les boosts pour privilégier les produits avec haute note ET nombreuses reviews ?

3. **Scalabilité :** Si vous aviez 10 millions de produits, quelles optimisations feriez-vous au mapping et aux requêtes ?

4. **UX :** Dans une vraie app e-commerce, quelle stratégie d'autocomplete choisiriez-vous : completion suggester ou edge n-grams ? Pourquoi ?

5. **Analyse métier :** Quelles agrégations supplémentaires pourriez-vous créer pour répondre à : "Quels sont les produits les plus rentables (prix élevé × nombre de ventes) ?"

---

## Ressources

- [Mapping Documentation](https://www.elastic.co/guide/en/elasticsearch/reference/current/mapping.html)
- [Multi-match Query](https://www.elastic.co/guide/en/elasticsearch/reference/current/query-dsl-multi-match-query.html)
- [Aggregations](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations.html)
- [Completion Suggester](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-suggesters.html#completion-suggester)
- [Search After](https://www.elastic.co/guide/en/elasticsearch/reference/current/paginate-search-results.html#search-after)
- [Highlighting](https://www.elastic.co/guide/en/elasticsearch/reference/current/highlighting.html)

---

**Bon TP ! 🚀**

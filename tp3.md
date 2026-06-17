# TP3 - Recherche géospatiale Airbnb avec optimisations avancées

**Module ELK - Chapitre 2**
**Durée estimée** : 3-4 heures
**Elastic Stack version** : 9.4.2

## Objectifs pédagogiques

À l'issue de ce TP, vous serez capable de :

- Travailler avec un dataset réel conséquent (50k+ listings Airbnb)
- Créer un mapping avec types géospatiaux (`geo_point`, `geo_shape`)
- Implémenter des recherches géographiques (distance, bounding box, polygones)
- Utiliser des nested objects pour des structures complexes
- Créer des agrégations géospatiales (geohash_grid, geo_bounds, geo_centroid)
- Optimiser les performances d'indexation et de recherche
- Monitorer et analyser les requêtes lentes
- Utiliser des scripts Painless pour des calculs personnalisés
- Construire un système de recherche de logements complet

## Prérequis

- Stack Docker du Chapitre 1 fonctionnelle (Elasticsearch + Kibana)
- Python 3.8+ installé
- `pip install pandas requests faker`
- Avoir complété le TP1 et TP2
- 8 GB RAM minimum pour Docker

## Architecture du projet

Nous allons créer un moteur de recherche de logements Airbnb avec :

- **50,000+ listings** (Paris, New York, Londres, Barcelona, Amsterdam)
- **Géolocalisation précise** (latitude/longitude)
- **Recherche par distance** (logements dans un rayon de X km)
- **Recherche par zone** (rectangle, polygone)
- **Filtres multi-critères** (prix, type, équipements, note)
- **Agrégations géospatiales** (heatmap, prix moyen par quartier)
- **Nested objects** (reviews, amenities)
- **Performance optimisée** pour des recherches rapides

---

## Partie 1 : Préparation du dataset (30min)

### 1.1 - Télécharger et préparer le dataset

Nous utilisons le **Airbnb Open Data** de plusieurs villes.

**Option 1 : Utiliser le script Python fourni**

Téléchargez le script `tp3-airbnb-dataset.py` fourni avec le TP.

```bash
python3 tp3-airbnb-dataset.py
```

Le script va :
1. Télécharger les datasets Airbnb de Kaggle/Inside Airbnb
2. Nettoyer et normaliser les données
3. Générer 50,000+ listings avec géolocalisation
4. Créer un fichier `airbnb-listings.json` prêt pour l'indexation

**Option 2 : Télécharger manuellement**

Sources de données :
- [Inside Airbnb](http://insideairbnb.com/get-the-data/) (données réelles)
- [Kaggle Airbnb Datasets](https://www.kaggle.com/datasets/mysarahmadbhat/airbnb-listings-reviews)

### 1.2 - Structure du dataset

Chaque listing contient :

```json
{
  "listing_id": "12345",
  "name": "Cozy apartment in Marais",
  "description": "Beautiful 2-bedroom apartment in the heart of Paris...",
  "host": {
    "host_id": "67890",
    "host_name": "Marie",
    "host_since": "2015-03-12",
    "host_response_rate": 95,
    "host_is_superhost": true
  },
  "location": {
    "lat": 48.8566,
    "lon": 2.3522
  },
  "address": {
    "street": "15 Rue des Rosiers",
    "city": "Paris",
    "country": "France",
    "zipcode": "75004",
    "neighborhood": "Le Marais"
  },
  "property_type": "Apartment",
  "room_type": "Entire home/apt",
  "accommodates": 4,
  "bedrooms": 2,
  "beds": 2,
  "bathrooms": 1.5,
  "amenities": [
    "Wifi",
    "Kitchen",
    "Heating",
    "Washer",
    "Essentials",
    "TV"
  ],
  "price": 120.00,
  "currency": "EUR",
  "minimum_nights": 2,
  "maximum_nights": 30,
  "availability_365": 250,
  "number_of_reviews": 45,
  "rating": 4.8,
  "reviews": [
    {
      "review_id": "r1",
      "reviewer_name": "John",
      "date": "2026-05-10",
      "rating": 5,
      "comment": "Amazing place! Highly recommended."
    },
    {
      "review_id": "r2",
      "reviewer_name": "Sarah",
      "date": "2026-04-22",
      "rating": 4,
      "comment": "Great location, clean and comfortable."
    }
  ],
  "instant_bookable": true,
  "cancellation_policy": "flexible",
  "created_at": "2015-06-01T10:00:00",
  "last_updated": "2026-06-14T08:30:00"
}
```

---

## Partie 2 : Créer l'index avec mapping géospatial (45min)

### 2.1 - Supprimer l'index s'il existe

```bash
DELETE /airbnb-listings
```

### 2.2 - Créer l'index avec mapping complet

```json
PUT /airbnb-listings
{
  "settings": {
    "number_of_shards": 2,
    "number_of_replicas": 0,
    "refresh_interval": "30s",
    "max_result_window": 50000,
    "analysis": {
      "analyzer": {
        "address_analyzer": {
          "type": "custom",
          "tokenizer": "standard",
          "filter": ["lowercase", "asciifolding"]
        }
      }
    }
  },
  "mappings": {
    "properties": {
      "listing_id": {
        "type": "keyword"
      },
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
      "host": {
        "properties": {
          "host_id": {
            "type": "keyword"
          },
          "host_name": {
            "type": "keyword"
          },
          "host_since": {
            "type": "date"
          },
          "host_response_rate": {
            "type": "byte"
          },
          "host_is_superhost": {
            "type": "boolean"
          }
        }
      },
      "location": {
        "type": "geo_point"
      },
      "address": {
        "properties": {
          "street": {
            "type": "text",
            "analyzer": "address_analyzer"
          },
          "city": {
            "type": "keyword"
          },
          "country": {
            "type": "keyword"
          },
          "zipcode": {
            "type": "keyword"
          },
          "neighborhood": {
            "type": "keyword",
            "fields": {
              "text": {
                "type": "text"
              }
            }
          }
        }
      },
      "property_type": {
        "type": "keyword"
      },
      "room_type": {
        "type": "keyword"
      },
      "accommodates": {
        "type": "integer"
      },
      "bedrooms": {
        "type": "integer"
      },
      "beds": {
        "type": "integer"
      },
      "bathrooms": {
        "type": "half_float"
      },
      "amenities": {
        "type": "keyword"
      },
      "price": {
        "type": "float"
      },
      "currency": {
        "type": "keyword"
      },
      "minimum_nights": {
        "type": "short"
      },
      "maximum_nights": {
        "type": "short"
      },
      "availability_365": {
        "type": "short"
      },
      "number_of_reviews": {
        "type": "integer"
      },
      "rating": {
        "type": "half_float"
      },
      "reviews": {
        "type": "nested",
        "properties": {
          "review_id": {
            "type": "keyword"
          },
          "reviewer_name": {
            "type": "keyword"
          },
          "date": {
            "type": "date"
          },
          "rating": {
            "type": "byte"
          },
          "comment": {
            "type": "text"
          }
        }
      },
      "instant_bookable": {
        "type": "boolean"
      },
      "cancellation_policy": {
        "type": "keyword"
      },
      "created_at": {
        "type": "date"
      },
      "last_updated": {
        "type": "date"
      }
    }
  }
}
```

**Points clés du mapping :**

- **`location` (geo_point)** : permet les recherches géographiques
- **`host` (object)** : structure imbriquée simple
- **`reviews` (nested)** : permet de requêter dans les reviews indépendamment
- **`amenities` (keyword array)** : liste d'équipements
- **`refresh_interval: 30s`** : optimise l'indexation bulk
- **`number_of_shards: 2`** : distribution pour 50k+ docs

### 2.3 - Vérifier la création

```bash
GET /airbnb-listings/_mapping
```

### 2.4 - Tester le geo_point

Créer un document de test :

```json
POST /airbnb-listings/_doc/test
{
  "listing_id": "test",
  "name": "Test listing",
  "location": {
    "lat": 48.8566,
    "lon": 2.3522
  },
  "price": 100,
  "rating": 4.5
}
```

Vérifier l'indexation géospatiale :

```json
GET /airbnb-listings/_search
{
  "query": {
    "geo_distance": {
      "distance": "1km",
      "location": {
        "lat": 48.8566,
        "lon": 2.3522
      }
    }
  }
}
```

Si le document `test` est retourné → géolocalisation OK ✅

---

## Partie 3 : Indexation du dataset (30min)

### 3.1 - Exécuter le script d'indexation

```bash
python3 tp3-airbnb-dataset.py --index
```

Le script va :
1. Lire le fichier `airbnb-listings.json`
2. Indexer par batch de 1000 documents via Bulk API
3. Afficher la progression (barre de progression)
4. Afficher un résumé final

**Temps d'indexation attendu** : 2-5 minutes pour 50k docs

### 3.2 - Vérifier l'indexation

```bash
GET /airbnb-listings/_count
```

**Résultat attendu** : `{"count": 50000}` (ou plus)

### 3.3 - Optimiser après l'indexation

Une fois l'indexation terminée, optimisez les performances de recherche :

```json
# Remettre refresh_interval à 1s
PUT /airbnb-listings/_settings
{
  "index.refresh_interval": "1s"
}

# Force merge pour optimiser les segments
POST /airbnb-listings/_forcemerge?max_num_segments=1

# Rafraîchir l'index
POST /airbnb-listings/_refresh
```

**Explication** :
- **`refresh_interval: 30s`** pendant l'indexation → moins de refreshes, plus rapide
- **`refresh_interval: 1s`** après → documents visibles rapidement
- **`_forcemerge`** : fusionne les segments Lucene → recherches plus rapides

### 3.4 - Statistiques de l'index

```json
GET /airbnb-listings/_stats?human
```

**Vérifiez** :
- `docs.count` : ~50,000
- `store.size` : ~50-100 MB
- `segments.count` : 1 (après forcemerge)

---

## Partie 4 : Recherches géospatiales (60min)

### 4.1 - Recherche par distance (geo_distance)

**Cas d'usage** : Trouver tous les logements dans un rayon de 2 km autour de la Tour Eiffel (48.8584°N, 2.2945°E).

```json
GET /airbnb-listings/_search
{
  "query": {
    "bool": {
      "filter": [
        {
          "geo_distance": {
            "distance": "2km",
            "location": {
              "lat": 48.8584,
              "lon": 2.2945
            }
          }
        }
      ]
    }
  },
  "size": 10,
  "sort": [
    {
      "_geo_distance": {
        "location": {
          "lat": 48.8584,
          "lon": 2.2945
        },
        "order": "asc",
        "unit": "km"
      }
    }
  ],
  "_source": ["name", "location", "price", "rating"],
  "script_fields": {
    "distance_km": {
      "script": {
        "source": "doc['location'].arcDistance(params.lat, params.lon) / 1000",
        "params": {
          "lat": 48.8584,
          "lon": 2.2945
        }
      }
    }
  }
}
```

**Points clés** :
- **`geo_distance`** : filtre par rayon
- **`_geo_distance` sort** : trie par distance croissante
- **`script_fields`** : calcule la distance en km avec Painless

**Exercice 4.1.1** : Modifier la requête pour chercher dans un rayon de 5 km et limiter aux logements avec `price < 150`.

---

### 4.2 - Recherche par bounding box (geo_bounding_box)

**Cas d'usage** : Trouver tous les logements dans un rectangle défini (ex: quartier Le Marais à Paris).

```json
GET /airbnb-listings/_search
{
  "query": {
    "bool": {
      "filter": [
        {
          "geo_bounding_box": {
            "location": {
              "top_left": {
                "lat": 48.8650,
                "lon": 2.3500
              },
              "bottom_right": {
                "lat": 48.8500,
                "lon": 2.3700
              }
            }
          }
        }
      ]
    }
  },
  "size": 20
}
```

**Exercice 4.2.1** : Définir un bounding box pour couvrir le centre de votre ville préférée dans le dataset.

---

### 4.3 - Recherche par polygone (geo_polygon)

**Cas d'usage** : Trouver tous les logements dans une zone irrégulière (ex: limites administratives d'un arrondissement).

```json
GET /airbnb-listings/_search
{
  "query": {
    "bool": {
      "filter": [
        {
          "geo_polygon": {
            "location": {
              "points": [
                { "lat": 48.8600, "lon": 2.3500 },
                { "lat": 48.8650, "lon": 2.3600 },
                { "lat": 48.8550, "lon": 2.3650 },
                { "lat": 48.8500, "lon": 2.3550 }
              ]
            }
          }
        }
      ]
    }
  }
}
```

---

### 4.4 - Combiner géolocalisation et filtres métier

**Cas d'usage** : Logements dans un rayon de 3 km, prix 50-200€, note ≥ 4.5, au moins 2 chambres, wifi inclus.

```json
GET /airbnb-listings/_search
{
  "query": {
    "bool": {
      "filter": [
        {
          "geo_distance": {
            "distance": "3km",
            "location": {
              "lat": 48.8566,
              "lon": 2.3522
            }
          }
        },
        {
          "range": {
            "price": {
              "gte": 50,
              "lte": 200
            }
          }
        },
        {
          "range": {
            "rating": {
              "gte": 4.5
            }
          }
        },
        {
          "range": {
            "bedrooms": {
              "gte": 2
            }
          }
        },
        {
          "term": {
            "amenities": "Wifi"
          }
        }
      ]
    }
  },
  "sort": [
    {
      "_geo_distance": {
        "location": {
          "lat": 48.8566,
          "lon": 2.3522
        },
        "order": "asc",
        "unit": "km"
      }
    },
    { "rating": "desc" }
  ],
  "size": 20
}
```

**Exercice 4.4.1** : Créer une requête pour un voyageur cherchant :
- Logement à New York (40.7128°N, 74.0060°W)
- Rayon de 5 km
- Prix < 100 USD
- Superhost uniquement (`host.host_is_superhost: true`)
- Réservation instantanée (`instant_bookable: true`)

---

### 4.5 - Recherche dans les nested objects (reviews)

**Cas d'usage** : Trouver les logements ayant au moins une review avec rating = 5 en 2026.

```json
GET /airbnb-listings/_search
{
  "query": {
    "nested": {
      "path": "reviews",
      "query": {
        "bool": {
          "must": [
            {
              "term": {
                "reviews.rating": 5
              }
            },
            {
              "range": {
                "reviews.date": {
                  "gte": "2026-01-01",
                  "lte": "2026-12-31"
                }
              }
            }
          ]
        }
      },
      "inner_hits": {
        "size": 3,
        "_source": ["reviews.reviewer_name", "reviews.rating", "reviews.comment"]
      }
    }
  },
  "size": 10
}
```

**Points clés** :
- **`nested` query** : requête indépendante sur chaque review
- **`inner_hits`** : retourne les reviews matchées (pas toutes)

**Exercice 4.5.1** : Trouver les logements avec au moins une review contenant le mot "amazing" dans le commentaire.

---

## Partie 5 : Agrégations géospatiales (45min)

### 5.1 - Geohash Grid : Heatmap des logements

**Cas d'usage** : Créer une heatmap pour visualiser la densité de logements par zone.

```json
GET /airbnb-listings/_search
{
  "size": 0,
  "aggs": {
    "heatmap": {
      "geohash_grid": {
        "field": "location",
        "precision": 5
      },
      "aggs": {
        "avg_price": {
          "avg": {
            "field": "price"
          }
        },
        "centroid": {
          "geo_centroid": {
            "field": "location"
          }
        }
      }
    }
  }
}
```

**Résultat** :
```json
{
  "aggregations": {
    "heatmap": {
      "buckets": [
        {
          "key": "u09tv",
          "doc_count": 1250,
          "avg_price": { "value": 135.5 },
          "centroid": {
            "location": { "lat": 48.8566, "lon": 2.3522 }
          }
        },
        ...
      ]
    }
  }
}
```

**Precision** :
- `1` : ~5000 km (continent)
- `5` : ~5 km (quartier)
- `7` : ~150 m (rue)
- `12` : ~1 cm (très précis)

**Exercice 5.1.1** : Tester avec `precision: 7` pour voir les détails au niveau des rues.

---

### 5.2 - Geo Bounds : Trouver le rectangle englobant

**Cas d'usage** : Calculer les coordonnées min/max pour centrer une carte.

```json
GET /airbnb-listings/_search
{
  "size": 0,
  "query": {
    "term": {
      "address.city": "Paris"
    }
  },
  "aggs": {
    "viewport": {
      "geo_bounds": {
        "field": "location"
      }
    }
  }
}
```

**Résultat** :
```json
{
  "aggregations": {
    "viewport": {
      "bounds": {
        "top_left": { "lat": 48.9020, "lon": 2.2241 },
        "bottom_right": { "lat": 48.8155, "lon": 2.4699 }
      }
    }
  }
}
```

Utilisez ces coordonnées pour centrer une carte Leaflet/Google Maps.

---

### 5.3 - Prix moyen par quartier avec tri par distance

```json
GET /airbnb-listings/_search
{
  "size": 0,
  "aggs": {
    "neighborhoods": {
      "terms": {
        "field": "address.neighborhood",
        "size": 20,
        "order": {
          "avg_price": "desc"
        }
      },
      "aggs": {
        "avg_price": {
          "avg": {
            "field": "price"
          }
        },
        "avg_rating": {
          "avg": {
            "field": "rating"
          }
        },
        "count_superhosts": {
          "filter": {
            "term": {
              "host.host_is_superhost": true
            }
          }
        }
      }
    }
  }
}
```

**Exercice 5.3.1** : Identifier les 5 quartiers les plus chers et les 5 les moins chers.

---

### 5.4 - Amenities les plus populaires

```json
GET /airbnb-listings/_search
{
  "size": 0,
  "aggs": {
    "top_amenities": {
      "terms": {
        "field": "amenities",
        "size": 20
      }
    }
  }
}
```

**Exercice 5.4.1** : Filtrer uniquement les logements avec `price > 200` et voir si les amenities diffèrent.

---

### 5.5 - Histogram : Distribution des prix

```json
GET /airbnb-listings/_search
{
  "size": 0,
  "aggs": {
    "price_distribution": {
      "histogram": {
        "field": "price",
        "interval": 50,
        "min_doc_count": 1
      }
    }
  }
}
```

---

## Partie 6 : Optimisations avancées (45min)

### 6.1 - Monitoring des requêtes lentes

**Activer le slow log pour les recherches** :

```json
PUT /airbnb-listings/_settings
{
  "index.search.slowlog.threshold.query.warn": "1s",
  "index.search.slowlog.threshold.query.info": "500ms",
  "index.search.slowlog.threshold.query.debug": "200ms",
  "index.search.slowlog.threshold.fetch.warn": "1s"
}
```

**Exécuter une requête lente** :

```json
GET /airbnb-listings/_search
{
  "query": {
    "match_all": {}
  },
  "size": 10000
}
```

**Consulter les logs** :

```bash
docker exec es01 tail -f /usr/share/elasticsearch/logs/docker-cluster_index_search_slowlog.log
```

**Exercice 6.1.1** : Identifier une requête lente dans vos tests et analyser pourquoi elle est lente.

---

### 6.2 - Scripts Painless personnalisés

**Cas d'usage** : Calculer le "value score" = (rating × 10) / price.

```json
GET /airbnb-listings/_search
{
  "query": {
    "function_score": {
      "query": {
        "match_all": {}
      },
      "script_score": {
        "script": {
          "source": """
            double rating = doc['rating'].size() > 0 ? doc['rating'].value : 0;
            double price = doc['price'].size() > 0 ? doc['price'].value : 1;
            return rating * 10 / price;
          """
        }
      }
    }
  },
  "size": 10,
  "sort": [
    "_score"
  ]
}
```

**Exercice 6.2.1** : Créer un script qui calcule un "superhost bonus" : +20% de score si `host.host_is_superhost == true`.

---

### 6.3 - Runtime fields pour calculs dynamiques

**Créer un runtime field pour la disponibilité en pourcentage** :

```json
GET /airbnb-listings/_search
{
  "runtime_mappings": {
    "availability_percent": {
      "type": "double",
      "script": {
        "source": "emit(doc['availability_365'].value / 3.65)"
      }
    }
  },
  "query": {
    "range": {
      "availability_percent": {
        "gte": 50
      }
    }
  },
  "fields": ["name", "availability_percent"],
  "_source": false
}
```

**Exercice 6.3.1** : Créer un runtime field `price_per_person` = `price / accommodates`.

---

### 6.4 - Index lifecycle management (bonus)

Pour un dataset en production, configurez ILM pour archiver les vieux listings :

```json
PUT _ilm/policy/airbnb-policy
{
  "policy": {
    "phases": {
      "hot": {
        "actions": {
          "rollover": {
            "max_size": "50GB",
            "max_age": "30d"
          }
        }
      },
      "warm": {
        "min_age": "7d",
        "actions": {
          "forcemerge": {
            "max_num_segments": 1
          }
        }
      },
      "delete": {
        "min_age": "90d",
        "actions": {
          "delete": {}
        }
      }
    }
  }
}
```

---

## Partie 7 : Cas d'usage business complets (60min)

### 7.1 - Dashboard de statistiques hôte

**Objectif** : Afficher les stats d'un hôte spécifique.

```json
GET /airbnb-listings/_search
{
  "query": {
    "term": {
      "host.host_id": "67890"
    }
  },
  "size": 0,
  "aggs": {
    "total_listings": {
      "value_count": {
        "field": "listing_id"
      }
    },
    "avg_price": {
      "avg": {
        "field": "price"
      }
    },
    "avg_rating": {
      "avg": {
        "field": "rating"
      }
    },
    "total_reviews": {
      "sum": {
        "field": "number_of_reviews"
      }
    },
    "property_types": {
      "terms": {
        "field": "property_type"
      }
    }
  }
}
```

---

### 7.2 - Recherche de "deals" (meilleur rapport qualité/prix)

**Objectif** : Trouver les logements avec rating élevé et prix bas.

```json
GET /airbnb-listings/_search
{
  "query": {
    "function_score": {
      "query": {
        "bool": {
          "filter": [
            {
              "range": {
                "rating": {
                  "gte": 4.5
                }
              }
            },
            {
              "range": {
                "number_of_reviews": {
                  "gte": 10
                }
              }
            }
          ]
        }
      },
      "functions": [
        {
          "field_value_factor": {
            "field": "rating",
            "factor": 2,
            "modifier": "sqrt"
          }
        },
        {
          "script_score": {
            "script": {
              "source": "1 / (doc['price'].value + 1)"
            }
          }
        }
      ],
      "score_mode": "multiply",
      "boost_mode": "replace"
    }
  },
  "size": 20,
  "sort": [
    "_score"
  ]
}
```

---

### 7.3 - Recommandation "Similar listings"

**Objectif** : Trouver des logements similaires à un listing donné.

```json
GET /airbnb-listings/_search
{
  "query": {
    "more_like_this": {
      "fields": ["name", "description", "address.neighborhood"],
      "like": [
        {
          "_index": "airbnb-listings",
          "_id": "12345"
        }
      ],
      "min_term_freq": 1,
      "max_query_terms": 12
    }
  },
  "size": 5
}
```

---

## Partie 8 : Visualisation Kibana (45min)

### 8.1 - Créer un Data View

1. Kibana → **Stack Management** → **Data Views**
2. **Create data view**
   - Name : `Airbnb Listings`
   - Index pattern : `airbnb-listings`
   - Timestamp : `created_at`
3. **Save**

### 8.2 - Explorer dans Discover

1. **Discover** → Select `Airbnb Listings`
2. Ajouter les champs : `name`, `address.city`, `price`, `rating`, `location`
3. Tester des requêtes KQL :
   ```
   address.city: "Paris" AND price < 150
   rating >= 4.5 AND host.host_is_superhost: true
   ```

### 8.3 - Créer une carte géographique (Maps)

1. **Menu** → **Maps**
2. **Add layer** → **Documents**
3. Sélectionner :
   - Index : `airbnb-listings`
   - Geospatial field : `location`
4. **Style** → Symboles colorés par prix :
   - Color by : `price`
   - Size by : `rating`
5. **Save**

**Résultat** : Heatmap interactive des logements Airbnb.

### 8.4 - Dashboard complet

**Créer 6 visualisations** :

**Viz 1 : Carte géographique (déjà créée)**

**Viz 2 : Top 10 villes par nombre de listings (Bar chart)**
- X-axis : Terms of `address.city`
- Y-axis : Count

**Viz 3 : Distribution des prix (Histogram)**
- X-axis : Histogram of `price` (interval: 50)
- Y-axis : Count

**Viz 4 : Prix moyen par type de logement (Pie chart)**
- Slice by : Terms of `property_type`
- Metric : Average of `price`

**Viz 5 : Superhosts vs réguliers (Metric)**
- Filters :
  - `host.host_is_superhost: true`
  - `host.host_is_superhost: false`
- Metric : Count

**Viz 6 : Top 20 amenities (Tag cloud)**
- Tags : Terms of `amenities` (size: 20)

**Assembler le dashboard** :
1. **Dashboards** → **Create dashboard**
2. Ajouter les 6 viz
3. Ajouter des filtres globaux : city, price range, rating
4. **Save** : "Airbnb Analytics"

---

## Partie 9 : Tests de performance (30min)

### 9.1 - Benchmark des requêtes géospatiales

**Test 1 : geo_distance simple**

```bash
time curl -X GET "localhost:9200/airbnb-listings/_search" -H 'Content-Type: application/json' -d'
{
  "query": {
    "geo_distance": {
      "distance": "5km",
      "location": { "lat": 48.8566, "lon": 2.3522 }
    }
  },
  "size": 100
}
'
```

**Test 2 : geo_distance + filtres complexes**

```bash
time curl -X GET "localhost:9200/airbnb-listings/_search" -H 'Content-Type: application/json' -d'
{
  "query": {
    "bool": {
      "filter": [
        { "geo_distance": { "distance": "5km", "location": { "lat": 48.8566, "lon": 2.3522 } } },
        { "range": { "price": { "lte": 150 } } },
        { "range": { "rating": { "gte": 4.0 } } },
        { "term": { "instant_bookable": true } }
      ]
    }
  },
  "size": 100
}
'
```

**Comparer les temps de réponse**.

---

### 9.2 - Impact du forcemerge

**Avant forcemerge** :

```bash
GET /airbnb-listings/_stats/segments
```

**Exécuter une requête de recherche et noter le temps**.

**Après forcemerge** :

```bash
POST /airbnb-listings/_forcemerge?max_num_segments=1
```

**Réexécuter la même requête et comparer**.

**Résultat attendu** : Gain de 10-30% après forcemerge.

---

## Troubleshooting

### Problème : geo_distance ne retourne rien

**Cause** : Coordonnées inversées (lon, lat au lieu de lat, lon).

**Solution** : Vérifier le format :
```json
"location": { "lat": 48.8566, "lon": 2.3522 }
```

### Problème : Nested query ne fonctionne pas

**Cause** : Field `reviews` n'est pas de type `nested`.

**Solution** : Recréer l'index avec le bon mapping.

### Problème : Requêtes lentes

**Solutions** :
1. Vérifier les slow logs
2. Utiliser `_explain` pour comprendre le scoring
3. Réduire `size` ou utiliser pagination
4. Ajouter des shards si dataset > 100k docs

---

## Livrables attendus

- [ ] Index `airbnb-listings` avec 50k+ documents
- [ ] Mapping géospatial correct (geo_point, nested)
- [ ] 10 requêtes géospatiales fonctionnelles
- [ ] 5 agrégations géospatiales avec résultats
- [ ] Dashboard Kibana avec carte interactive
- [ ] Script Painless personnalisé
- [ ] Analyse de performance (avant/après forcemerge)

---

## Ressources

- [Geo Queries Documentation](https://www.elastic.co/guide/en/elasticsearch/reference/current/geo-queries.html)
- [Nested Objects](https://www.elastic.co/guide/en/elasticsearch/reference/current/nested.html)
- [Painless Scripting](https://www.elastic.co/guide/en/elasticsearch/reference/current/modules-scripting-painless.html)
- [Kibana Maps](https://www.elastic.co/guide/en/kibana/current/maps.html)
- [Inside Airbnb](http://insideairbnb.com/)

---

**Bon TP ! 🚀**

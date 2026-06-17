#!/usr/bin/env python3
"""
Script de génération et d'indexation du dataset Airbnb pour le TP3
Module ELK - Chapitre 2
Elastic Stack 9.4.2

Usage:
    python3 tp3-airbnb-dataset.py              # Génère le fichier JSON
    python3 tp3-airbnb-dataset.py --index      # Génère ET indexe dans Elasticsearch
"""

import json
import random
import argparse
from datetime import datetime, timedelta
from faker import Faker
import requests

# Configuration
ELASTICSEARCH_URL = "http://localhost:9200"
INDEX_NAME = "airbnb-listings"
NUM_LISTINGS = 50000
BATCH_SIZE = 1000

# Initialisation Faker
fake = Faker(['en_US', 'fr_FR', 'en_GB', 'es_ES', 'nl_NL'])

# Données réalistes pour chaque ville
CITIES = {
    "Paris": {
        "country": "France",
        "currency": "EUR",
        "center": {"lat": 48.8566, "lon": 2.3522},
        "radius": 0.08,  # ~8km
        "neighborhoods": [
            "Le Marais", "Saint-Germain-des-Prés", "Montmartre",
            "Quartier Latin", "Bastille", "Belleville", "Oberkampf",
            "Châtelet", "Opéra", "Champs-Élysées", "Invalides"
        ],
        "avg_price": 120,
        "price_variance": 80
    },
    "New York": {
        "country": "USA",
        "currency": "USD",
        "center": {"lat": 40.7128, "lon": -74.0060},
        "radius": 0.10,
        "neighborhoods": [
            "Manhattan", "Brooklyn", "Queens", "Bronx",
            "Williamsburg", "East Village", "SoHo", "Chelsea",
            "Upper West Side", "Harlem", "Financial District"
        ],
        "avg_price": 150,
        "price_variance": 100
    },
    "London": {
        "country": "UK",
        "currency": "GBP",
        "center": {"lat": 51.5074, "lon": -0.1278},
        "radius": 0.12,
        "neighborhoods": [
            "Westminster", "Camden", "Shoreditch", "Kensington",
            "Notting Hill", "Chelsea", "Hackney", "Islington",
            "Soho", "Covent Garden", "Tower Hamlets"
        ],
        "avg_price": 140,
        "price_variance": 90
    },
    "Barcelona": {
        "country": "Spain",
        "currency": "EUR",
        "center": {"lat": 41.3851, "lon": 2.1734},
        "radius": 0.06,
        "neighborhoods": [
            "Eixample", "Gràcia", "Ciutat Vella", "Sants-Montjuïc",
            "Sarrià-Sant Gervasi", "Horta-Guinardó", "Poblenou",
            "El Born", "Gothic Quarter", "Raval"
        ],
        "avg_price": 90,
        "price_variance": 60
    },
    "Amsterdam": {
        "country": "Netherlands",
        "currency": "EUR",
        "center": {"lat": 52.3676, "lon": 4.9041},
        "radius": 0.05,
        "neighborhoods": [
            "Jordaan", "De Pijp", "Oud-West", "Centrum",
            "Noord", "Oost", "Zuid", "Westerpark", "Plantage"
        ],
        "avg_price": 110,
        "price_variance": 70
    }
}

PROPERTY_TYPES = [
    "Apartment", "House", "Loft", "Townhouse", "Condominium",
    "Guesthouse", "Studio", "Villa", "Bungalow"
]

ROOM_TYPES = [
    "Entire home/apt", "Private room", "Shared room", "Hotel room"
]

AMENITIES_POOL = [
    "Wifi", "Kitchen", "Heating", "Air conditioning", "Washer",
    "Dryer", "TV", "Essentials", "Hair dryer", "Iron",
    "Hangers", "Laptop friendly workspace", "Hot water",
    "Bed linens", "Extra pillows and blankets", "Coffee maker",
    "Dishes and silverware", "Refrigerator", "Microwave", "Oven",
    "Stove", "Dishwasher", "Elevator", "Free parking on premises",
    "Gym", "Pool", "Balcony", "Patio", "Garden", "BBQ grill"
]

CANCELLATION_POLICIES = ["flexible", "moderate", "strict", "super_strict_30"]

def random_location(city_data):
    """Génère une coordonnée aléatoire dans une ville."""
    center = city_data["center"]
    radius = city_data["radius"]

    # Génération aléatoire dans un rayon
    angle = random.uniform(0, 2 * 3.14159)
    distance = random.uniform(0, radius)

    lat = center["lat"] + distance * (random.random() - 0.5) * 2
    lon = center["lon"] + distance * (random.random() - 0.5) * 2

    return {"lat": round(lat, 6), "lon": round(lon, 6)}

def generate_reviews(num_reviews):
    """Génère des reviews réalistes."""
    reviews = []
    comments = [
        "Amazing place! Highly recommended.",
        "Great location, clean and comfortable.",
        "Perfect for a weekend getaway.",
        "The host was very helpful and responsive.",
        "Exactly as described in the listing.",
        "Wonderful experience, would stay again!",
        "Nice apartment, but a bit noisy at night.",
        "Good value for money.",
        "Very cozy and well-equipped.",
        "Excellent communication with the host.",
        "Beautiful view and great amenities.",
        "Could use some updates, but overall good.",
        "Fantastic stay! Everything was perfect.",
        "The neighborhood was vibrant and safe.",
        "Spacious and well-maintained property."
    ]

    for i in range(num_reviews):
        date = fake.date_between(start_date='-2y', end_date='today')
        reviews.append({
            "review_id": f"r{fake.uuid4()}",
            "reviewer_name": fake.first_name(),
            "date": date.isoformat(),
            "rating": random.randint(3, 5),
            "comment": random.choice(comments)
        })

    return reviews

def generate_listing(listing_num):
    """Génère un listing Airbnb complet."""
    # Choisir une ville
    city_name = random.choice(list(CITIES.keys()))
    city_data = CITIES[city_name]

    # Informations de base
    property_type = random.choice(PROPERTY_TYPES)
    room_type = random.choice(ROOM_TYPES)

    # Capacité
    bedrooms = random.randint(0, 5) if room_type == "Entire home/apt" else random.randint(0, 2)
    beds = max(1, bedrooms + random.randint(-1, 1))
    bathrooms = random.choice([1.0, 1.5, 2.0, 2.5, 3.0]) if bedrooms >= 2 else 1.0
    accommodates = max(1, bedrooms * 2 + random.randint(-1, 2))

    # Prix (basé sur la ville, type, et capacité)
    base_price = city_data["avg_price"]
    price_modifier = 1.0
    if room_type == "Entire home/apt":
        price_modifier = 1.5
    elif room_type == "Private room":
        price_modifier = 0.7
    else:
        price_modifier = 0.4

    price = round(base_price * price_modifier * (1 + bedrooms * 0.2) + random.uniform(-city_data["price_variance"], city_data["price_variance"]), 2)
    price = max(20.0, price)  # Prix minimum

    # Hôte
    host_since = fake.date_between(start_date='-10y', end_date='-1y')
    is_superhost = random.random() < 0.25  # 25% superhosts

    # Reviews
    num_reviews = random.randint(0, 150)
    rating = round(random.uniform(3.5, 5.0), 1) if num_reviews > 0 else 0

    # Amenities
    num_amenities = random.randint(5, 15)
    amenities = random.sample(AMENITIES_POOL, num_amenities)

    # Générer le listing
    listing = {
        "listing_id": f"lst{listing_num:06d}",
        "name": f"{property_type} in {random.choice(city_data['neighborhoods'])}",
        "description": fake.text(max_nb_chars=200),
        "host": {
            "host_id": f"h{random.randint(100000, 999999)}",
            "host_name": fake.first_name(),
            "host_since": host_since.isoformat(),
            "host_response_rate": random.randint(70, 100),
            "host_is_superhost": is_superhost
        },
        "location": random_location(city_data),
        "address": {
            "street": fake.street_address(),
            "city": city_name,
            "country": city_data["country"],
            "zipcode": fake.postcode(),
            "neighborhood": random.choice(city_data["neighborhoods"])
        },
        "property_type": property_type,
        "room_type": room_type,
        "accommodates": accommodates,
        "bedrooms": bedrooms,
        "beds": beds,
        "bathrooms": bathrooms,
        "amenities": amenities,
        "price": price,
        "currency": city_data["currency"],
        "minimum_nights": random.choice([1, 2, 3, 7]),
        "maximum_nights": random.choice([30, 60, 90, 365]),
        "availability_365": random.randint(0, 365),
        "number_of_reviews": num_reviews,
        "rating": rating,
        "reviews": generate_reviews(min(3, num_reviews)) if num_reviews > 0 else [],
        "instant_bookable": random.random() < 0.6,
        "cancellation_policy": random.choice(CANCELLATION_POLICIES),
        "created_at": host_since.isoformat() + "T10:00:00",
        "last_updated": datetime.now().isoformat()
    }

    # Ajouter le champ suggest pour l'autocomplete
    listing["suggest"] = {
        "input": [listing["name"], city_name, listing["address"]["neighborhood"]],
        "weight": num_reviews + 1
    }

    return listing

def generate_dataset(num_listings):
    """Génère l'ensemble du dataset."""
    print(f"🔄 Génération de {num_listings} listings Airbnb...")

    listings = []
    for i in range(1, num_listings + 1):
        listings.append(generate_listing(i))

        if i % 5000 == 0:
            print(f"   ✅ {i}/{num_listings} générés")

    print(f"✅ {num_listings} listings générés avec succès!")
    return listings

def save_to_file(listings, filename="airbnb-listings.json"):
    """Sauvegarde le dataset dans un fichier JSON."""
    print(f"💾 Sauvegarde dans {filename}...")

    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(listings, f, indent=2, ensure_ascii=False)

    print(f"✅ Dataset sauvegardé dans {filename}")

def index_to_elasticsearch(listings):
    """Indexe les listings dans Elasticsearch via Bulk API."""
    print(f"🔄 Indexation dans Elasticsearch ({ELASTICSEARCH_URL}/{INDEX_NAME})...")

    # Vérifier la connexion
    try:
        response = requests.get(ELASTICSEARCH_URL)
        response.raise_for_status()
        print(f"✅ Connexion à Elasticsearch OK")
    except Exception as e:
        print(f"❌ Erreur de connexion à Elasticsearch: {e}")
        return

    # Indexation par batch
    total_indexed = 0
    errors = 0

    for i in range(0, len(listings), BATCH_SIZE):
        batch = listings[i:i + BATCH_SIZE]

        # Construire le payload bulk
        bulk_data = []
        for listing in batch:
            # Action
            bulk_data.append(json.dumps({"index": {"_index": INDEX_NAME, "_id": listing["listing_id"]}}))
            # Document
            bulk_data.append(json.dumps(listing))

        bulk_payload = "\n".join(bulk_data) + "\n"

        # Envoyer la requête bulk
        try:
            response = requests.post(
                f"{ELASTICSEARCH_URL}/_bulk",
                headers={"Content-Type": "application/x-ndjson"},
                data=bulk_payload
            )
            response.raise_for_status()

            result = response.json()

            # Compter les erreurs
            if result.get("errors"):
                for item in result.get("items", []):
                    if "error" in item.get("index", {}):
                        errors += 1

            total_indexed += len(batch)
            print(f"   ✅ {total_indexed}/{len(listings)} indexés ({errors} erreurs)")

        except Exception as e:
            print(f"   ❌ Erreur lors de l'indexation du batch {i//BATCH_SIZE + 1}: {e}")
            errors += len(batch)

    print(f"\n✅ Indexation terminée: {total_indexed} documents, {errors} erreurs")

    # Rafraîchir l'index
    print("🔄 Rafraîchissement de l'index...")
    try:
        requests.post(f"{ELASTICSEARCH_URL}/{INDEX_NAME}/_refresh")
        print("✅ Index rafraîchi")
    except Exception as e:
        print(f"⚠️  Erreur lors du refresh: {e}")

    # Afficher le count final
    try:
        response = requests.get(f"{ELASTICSEARCH_URL}/{INDEX_NAME}/_count")
        count = response.json().get("count", 0)
        print(f"📊 Total de documents dans l'index: {count}")
    except Exception as e:
        print(f"⚠️  Impossible de récupérer le count: {e}")

def main():
    parser = argparse.ArgumentParser(description="Génération du dataset Airbnb pour TP3")
    parser.add_argument("--index", action="store_true", help="Indexer directement dans Elasticsearch")
    parser.add_argument("--num", type=int, default=NUM_LISTINGS, help=f"Nombre de listings à générer (défaut: {NUM_LISTINGS})")
    parser.add_argument("--output", type=str, default="airbnb-listings.json", help="Fichier de sortie")

    args = parser.parse_args()

    print("=" * 60)
    print("  Générateur de Dataset Airbnb - TP3 ELK")
    print("=" * 60)
    print()

    # Générer le dataset
    listings = generate_dataset(args.num)

    # Sauvegarder dans un fichier
    save_to_file(listings, args.output)

    # Indexer si demandé
    if args.index:
        print()
        index_to_elasticsearch(listings)

    print()
    print("=" * 60)
    print("✅ Terminé!")
    print("=" * 60)
    print()
    print("Prochaines étapes:")
    if not args.index:
        print(f"  1. Vérifier le fichier {args.output}")
        print(f"  2. Exécuter avec --index pour indexer dans Elasticsearch:")
        print(f"     python3 {__file__} --index")
    else:
        print("  1. Vérifier l'index dans Kibana:")
        print("     GET /airbnb-listings/_count")
        print("  2. Commencer le TP3 !")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Script de génération de dataset e-commerce pour le TP1
Module ELK - Chapitre 1
Elastic Stack 9.4.2

Génère 10,000 produits pour tester :
- Statistiques d'index
- Segments et forcemerge
- Performance d'indexation
- Monitoring

Usage:
    python3 tp1-dataset.py              # Génère le fichier JSON
    python3 tp1-dataset.py --index      # Génère ET indexe dans Elasticsearch
"""

import json
import random
import argparse
from datetime import datetime, timedelta
from faker import Faker
import requests

# Configuration
ELASTICSEARCH_URL = "http://localhost:9200"
INDEX_NAME = "products"
NUM_PRODUCTS = 10000
BATCH_SIZE = 1000

# Initialisation Faker
fake = Faker(['en_US', 'fr_FR'])

# Catégories de produits
CATEGORIES = {
    "Electronics": {
        "subcategories": ["Computers", "Phones", "Audio", "Cameras", "Gaming", "Wearables"],
        "brands": ["Apple", "Samsung", "Sony", "Dell", "HP", "Lenovo", "Asus", "LG"],
        "price_range": (50, 3000),
        "tags": ["tech", "digital", "gadget", "innovation", "smart"]
    },
    "Accessories": {
        "subcategories": ["Cables", "Cases", "Chargers", "Keyboards", "Mice", "Headphones"],
        "brands": ["Logitech", "Razer", "Corsair", "Anker", "Belkin", "JBL"],
        "price_range": (10, 200),
        "tags": ["accessory", "peripheral", "gear", "essential"]
    },
    "Storage": {
        "subcategories": ["SSDs", "HDDs", "USB Drives", "Memory Cards", "NAS"],
        "brands": ["Samsung", "Western Digital", "Seagate", "SanDisk", "Crucial", "Kingston"],
        "price_range": (20, 500),
        "tags": ["storage", "data", "backup", "memory"]
    },
    "Home & Kitchen": {
        "subcategories": ["Appliances", "Cookware", "Furniture", "Decor", "Lighting"],
        "brands": ["Philips", "Bosch", "KitchenAid", "Dyson", "IKEA", "Xiaomi"],
        "price_range": (30, 800),
        "tags": ["home", "kitchen", "living", "comfort"]
    },
    "Sports & Outdoors": {
        "subcategories": ["Fitness", "Camping", "Cycling", "Running", "Water Sports"],
        "brands": ["Nike", "Adidas", "Under Armour", "Decathlon", "Patagonia", "Columbia"],
        "price_range": (25, 600),
        "tags": ["sport", "outdoor", "fitness", "active", "health"]
    },
    "Books & Media": {
        "subcategories": ["Fiction", "Non-Fiction", "Comics", "Music", "Movies"],
        "brands": ["Penguin", "HarperCollins", "Sony Music", "Universal", "Marvel"],
        "price_range": (5, 100),
        "tags": ["book", "media", "entertainment", "culture"]
    },
    "Clothing": {
        "subcategories": ["Men", "Women", "Kids", "Shoes", "Bags"],
        "brands": ["Zara", "H&M", "Uniqlo", "Gap", "Levi's", "Nike"],
        "price_range": (15, 300),
        "tags": ["fashion", "clothing", "style", "wear"]
    },
    "Toys & Games": {
        "subcategories": ["Board Games", "Video Games", "Puzzles", "Educational", "Outdoor"],
        "brands": ["LEGO", "Hasbro", "Mattel", "Nintendo", "Ravensburger"],
        "price_range": (10, 200),
        "tags": ["toy", "game", "fun", "play", "kids"]
    }
}

# Produits templates par catégorie
PRODUCT_TEMPLATES = {
    "Electronics": [
        "Laptop {brand} {model}",
        "{brand} Smartphone {model}",
        "Wireless Headphones {brand}",
        "Smart Watch {brand} {model}",
        "4K Monitor {brand} {size}\"",
        "Tablet {brand} {model}",
        "Digital Camera {brand}",
        "Gaming Console {brand}"
    ],
    "Accessories": [
        "Mechanical Keyboard {brand}",
        "Wireless Mouse {brand}",
        "USB-C Hub {brand}",
        "Phone Case {brand}",
        "Laptop Charger {brand}",
        "HDMI Cable {brand} {size}m"
    ],
    "Storage": [
        "External SSD {brand} {size}TB",
        "USB Flash Drive {brand} {size}GB",
        "Memory Card {brand} {size}GB",
        "Portable HDD {brand} {size}TB",
        "NAS Storage {brand}"
    ],
    "Home & Kitchen": [
        "Coffee Maker {brand}",
        "Vacuum Cleaner {brand}",
        "Air Purifier {brand}",
        "LED Lamp {brand}",
        "Blender {brand}",
        "Smart Thermostat {brand}"
    ],
    "Sports & Outdoors": [
        "Running Shoes {brand}",
        "Yoga Mat {brand}",
        "Camping Tent {brand}",
        "Bicycle {brand}",
        "Fitness Tracker {brand}",
        "Water Bottle {brand}"
    ],
    "Books & Media": [
        "{title} by {author}",
        "The Art of {topic}",
        "{genre} Collection",
        "Complete {series} Box Set"
    ],
    "Clothing": [
        "{brand} T-Shirt",
        "{brand} Jeans",
        "{brand} Sneakers",
        "{brand} Jacket",
        "{brand} Dress",
        "{brand} Backpack"
    ],
    "Toys & Games": [
        "{brand} Building Set",
        "Board Game: {title}",
        "Puzzle {pieces} pieces",
        "Action Figure {character}",
        "Educational Kit {brand}"
    ]
}

def generate_product_name(category, category_data):
    """Génère un nom de produit réaliste."""
    template = random.choice(PRODUCT_TEMPLATES.get(category, ["{brand} Product"]))
    brand = random.choice(category_data["brands"])

    # Remplacements
    name = template.replace("{brand}", brand)
    name = name.replace("{model}", f"{random.choice(['Pro', 'Max', 'Ultra', 'Plus', 'Mini', 'Air', 'Elite'])}")
    name = name.replace("{size}", str(random.choice([128, 256, 512, 1, 2, 4, 8, 24, 27, 32])))
    name = name.replace("{title}", fake.catch_phrase())
    name = name.replace("{author}", fake.name())
    name = name.replace("{topic}", random.choice(["Python", "Leadership", "Design", "Cooking", "Photography"]))
    name = name.replace("{genre}", random.choice(["Sci-Fi", "Mystery", "Romance", "Thriller", "Fantasy"]))
    name = name.replace("{series}", random.choice(["Harry Potter", "Marvel", "DC", "Star Wars", "LOTR"]))
    name = name.replace("{character}", fake.first_name())
    name = name.replace("{pieces}", str(random.choice([500, 1000, 1500, 2000, 3000])))

    return name

def generate_product(product_id, category, category_data):
    """Génère un produit complet."""
    # Prix
    min_price, max_price = category_data["price_range"]
    price = round(random.uniform(min_price, max_price), 2)

    # Stock
    in_stock = random.random() < 0.85  # 85% en stock
    stock_quantity = random.randint(0, 500) if in_stock else 0

    # Rating
    rating = round(random.uniform(2.5, 5.0), 1)
    num_reviews = int(random.expovariate(0.01)) if rating > 3.5 else random.randint(0, 20)

    # Tags
    base_tags = category_data["tags"]
    additional_tags = []
    if price > (min_price + max_price) / 2:
        additional_tags.append("premium")
    if in_stock and stock_quantity > 100:
        additional_tags.append("popular")
    if rating >= 4.5:
        additional_tags.append("bestseller")

    tags = random.sample(base_tags, k=min(3, len(base_tags))) + additional_tags

    # Dates
    created_at = fake.date_time_between(start_date='-2y', end_date='now')
    updated_at = fake.date_time_between(start_date=created_at, end_date='now')

    # Description
    descriptions = [
        f"High-quality {category.lower()} product with excellent features.",
        f"Premium {random.choice(category_data['brands'])} product designed for performance.",
        f"Best-selling item in the {random.choice(category_data['subcategories'])} category.",
        f"Durable and reliable {category.lower()} with modern design.",
        f"Professional-grade product perfect for daily use.",
        fake.text(max_nb_chars=150)
    ]

    product = {
        "product_id": f"PRD{product_id:06d}",
        "name": generate_product_name(category, category_data),
        "description": random.choice(descriptions),
        "category": category,
        "subcategory": random.choice(category_data["subcategories"]),
        "brand": random.choice(category_data["brands"]),
        "price": price,
        "currency": random.choice(["EUR", "USD", "GBP"]),
        "in_stock": in_stock,
        "stock_quantity": stock_quantity,
        "rating": rating,
        "num_reviews": num_reviews,
        "tags": tags,
        "weight_kg": round(random.uniform(0.1, 10.0), 2),
        "dimensions": {
            "length_cm": round(random.uniform(5, 50), 1),
            "width_cm": round(random.uniform(5, 40), 1),
            "height_cm": round(random.uniform(2, 30), 1)
        },
        "manufacturer": random.choice(category_data["brands"]),
        "warranty_months": random.choice([6, 12, 24, 36]),
        "created_at": created_at.isoformat(),
        "updated_at": updated_at.isoformat(),
        "discount_percent": random.choice([0, 0, 0, 5, 10, 15, 20, 25, 30]),
        "is_featured": random.random() < 0.1,
        "is_new": (datetime.now() - updated_at).days < 30
    }

    return product

def generate_dataset(num_products):
    """Génère l'ensemble du dataset."""
    print(f"🔄 Génération de {num_products} produits...")

    products = []
    category_list = list(CATEGORIES.keys())

    for i in range(1, num_products + 1):
        # Distribution réaliste des catégories
        weights = [0.25, 0.15, 0.10, 0.15, 0.10, 0.05, 0.12, 0.08]  # Electronics dominant
        category = random.choices(category_list, weights=weights)[0]
        category_data = CATEGORIES[category]

        product = generate_product(i, category, category_data)
        products.append(product)

        if i % 1000 == 0:
            print(f"   ✅ {i}/{num_products} générés")

    print(f"✅ {num_products} produits générés avec succès!")
    return products

def save_to_file(products, filename="products-dataset.json"):
    """Sauvegarde le dataset dans un fichier JSON."""
    print(f"💾 Sauvegarde dans {filename}...")

    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(products, f, indent=2, ensure_ascii=False)

    file_size_mb = len(json.dumps(products)) / (1024 * 1024)
    print(f"✅ Dataset sauvegardé ({file_size_mb:.2f} MB)")

def index_to_elasticsearch(products):
    """Indexe les produits dans Elasticsearch via Bulk API."""
    print(f"🔄 Indexation dans Elasticsearch ({ELASTICSEARCH_URL}/{INDEX_NAME})...")

    # Vérifier la connexion
    try:
        response = requests.get(ELASTICSEARCH_URL)
        response.raise_for_status()
        print(f"✅ Connexion à Elasticsearch OK")
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        return

    # Vérifier si l'index existe
    try:
        response = requests.head(f"{ELASTICSEARCH_URL}/{INDEX_NAME}")
        if response.status_code == 200:
            print(f"⚠️  L'index '{INDEX_NAME}' existe déjà")
            confirm = input("   Voulez-vous continuer et ajouter les documents ? (y/n): ")
            if confirm.lower() != 'y':
                print("❌ Indexation annulée")
                return
    except:
        pass

    # Indexation par batch
    total_indexed = 0
    errors = 0

    print(f"📊 Indexation par batch de {BATCH_SIZE} documents...")

    for i in range(0, len(products), BATCH_SIZE):
        batch = products[i:i + BATCH_SIZE]

        # Construire le payload bulk
        bulk_data = []
        for product in batch:
            bulk_data.append(json.dumps({"index": {"_index": INDEX_NAME}}))
            bulk_data.append(json.dumps(product))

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
            print(f"   ✅ {total_indexed}/{len(products)} indexés ({errors} erreurs)")

        except Exception as e:
            print(f"   ❌ Erreur batch {i//BATCH_SIZE + 1}: {e}")
            errors += len(batch)

    print(f"\n✅ Indexation terminée: {total_indexed} documents, {errors} erreurs")

    # Rafraîchir l'index
    print("🔄 Rafraîchissement de l'index...")
    try:
        requests.post(f"{ELASTICSEARCH_URL}/{INDEX_NAME}/_refresh")
        print("✅ Index rafraîchi")
    except Exception as e:
        print(f"⚠️  Erreur refresh: {e}")

    # Statistiques finales
    try:
        response = requests.get(f"{ELASTICSEARCH_URL}/{INDEX_NAME}/_count")
        count = response.json().get("count", 0)
        print(f"📊 Total documents dans l'index: {count}")

        response = requests.get(f"{ELASTICSEARCH_URL}/{INDEX_NAME}/_stats?human")
        stats = response.json()
        size = stats["_all"]["primaries"]["store"]["size"]
        segments = stats["_all"]["primaries"]["segments"]["count"]
        print(f"📊 Taille de l'index: {size}")
        print(f"📊 Nombre de segments: {segments}")

    except Exception as e:
        print(f"⚠️  Impossible de récupérer les stats: {e}")

def main():
    parser = argparse.ArgumentParser(description="Générateur de dataset e-commerce pour TP1")
    parser.add_argument("--index", action="store_true", help="Indexer dans Elasticsearch")
    parser.add_argument("--num", type=int, default=NUM_PRODUCTS, help=f"Nombre de produits (défaut: {NUM_PRODUCTS})")
    parser.add_argument("--output", type=str, default="products-dataset.json", help="Fichier de sortie")

    args = parser.parse_args()

    print("=" * 70)
    print("  Générateur de Dataset E-commerce - TP1 ELK")
    print("=" * 70)
    print()

    # Générer
    products = generate_dataset(args.num)

    # Sauvegarder
    save_to_file(products, args.output)

    # Statistiques du dataset
    print()
    print("📊 Statistiques du dataset:")
    categories_count = {}
    for p in products:
        categories_count[p["category"]] = categories_count.get(p["category"], 0) + 1

    for cat, count in sorted(categories_count.items(), key=lambda x: x[1], reverse=True):
        print(f"   - {cat}: {count} produits ({count/len(products)*100:.1f}%)")

    # Indexer si demandé
    if args.index:
        print()
        index_to_elasticsearch(products)

    print()
    print("=" * 70)
    print("✅ Terminé!")
    print("=" * 70)
    print()

    if not args.index:
        print("Prochaines étapes:")
        print(f"  1. Vérifier le fichier {args.output}")
        print(f"  2. Indexer dans Elasticsearch:")
        print(f"     python3 {__file__} --index")
    else:
        print("Prochaines étapes:")
        print("  1. Vérifier dans Kibana:")
        print(f"     GET /{INDEX_NAME}/_count")
        print(f"     GET /{INDEX_NAME}/_stats")
        print("  2. Tester les requêtes de recherche du TP1!")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Script de génération du dataset e-commerce pour TP2
Génère 500+ produits réalistes et les indexe via Bulk API

Dépendances :
    pip install faker requests

Usage :
    python3 tp2-dataset.py
"""

import json
import random
from datetime import datetime, timedelta
from faker import Faker
import requests

# Configuration
ES_HOST = "http://localhost:9200"
INDEX_NAME = "ecommerce-products"
NUM_PRODUCTS = 500

# Initialisation Faker (locale française pour noms réalistes)
fake = Faker(['fr_FR', 'en_US'])

# Données de référence
CATEGORIES = {
    "Electronics": {
        "subcategories": ["Smartphones", "Laptops", "Tablets", "Cameras", "Audio", "Wearables"],
        "brands": ["Samsung", "Apple", "Dell", "HP", "Lenovo", "Sony", "Canon", "Nikon", "Bose", "JBL"],
        "price_range": (50, 2000),
        "tags": ["wireless", "bluetooth", "USB-C", "4K", "HD", "portable", "rechargeable", "waterproof"]
    },
    "Fashion": {
        "subcategories": ["Men's Clothing", "Women's Clothing", "Shoes", "Accessories", "Bags"],
        "brands": ["Nike", "Adidas", "Zara", "H&M", "Levi's", "Puma", "Gucci", "Lacoste"],
        "price_range": (20, 500),
        "tags": ["cotton", "leather", "waterproof", "casual", "sport", "elegant", "summer", "winter"]
    },
    "Home & Kitchen": {
        "subcategories": ["Furniture", "Kitchen Appliances", "Decor", "Bedding", "Storage"],
        "brands": ["IKEA", "Philips", "Tefal", "Bosch", "KitchenAid", "Dyson", "Moulinex"],
        "price_range": (15, 800),
        "tags": ["eco-friendly", "modern", "compact", "stainless steel", "dishwasher safe", "energy efficient"]
    },
    "Sports & Outdoors": {
        "subcategories": ["Fitness", "Cycling", "Camping", "Water Sports", "Team Sports"],
        "brands": ["Nike", "Adidas", "Decathlon", "Quechua", "Wilson", "Speedo", "The North Face"],
        "price_range": (10, 600),
        "tags": ["lightweight", "durable", "waterproof", "breathable", "UV protection", "portable"]
    },
    "Beauty & Health": {
        "subcategories": ["Skincare", "Makeup", "Haircare", "Fragrances", "Wellness"],
        "brands": ["L'Oréal", "Nivea", "Maybelline", "Garnier", "Clarins", "The Body Shop"],
        "price_range": (5, 300),
        "tags": ["organic", "paraben-free", "hypoallergenic", "vegan", "dermatologist tested", "natural"]
    }
}

COLORS = ["Black", "White", "Blue", "Red", "Green", "Gray", "Silver", "Gold", "Pink", "Brown"]
SIZES = ["XS", "S", "M", "L", "XL", "XXL", "One Size"]


def generate_product_title(category, subcategory, brand):
    """Génère un titre de produit réaliste"""
    templates = [
        f"{brand} {subcategory} {fake.word().capitalize()}",
        f"{brand} {fake.word().capitalize()} {subcategory}",
        f"{subcategory} {brand} - {fake.catch_phrase()}",
        f"{brand} {subcategory} Pro {random.randint(1, 10)}",
        f"{subcategory} {brand} {random.choice(['Classic', 'Premium', 'Deluxe', 'Ultra', 'Max'])}"
    ]
    return random.choice(templates)


def generate_description(title, category, tags):
    """Génère une description de produit"""
    features = random.sample(tags, k=min(3, len(tags)))
    return (
        f"{title} - {fake.sentence(nb_words=10)} "
        f"Features: {', '.join(features)}. "
        f"{fake.paragraph(nb_sentences=2)}"
    )


def generate_product(product_id, category, category_data):
    """Génère un produit complet"""
    subcategory = random.choice(category_data["subcategories"])
    brand = random.choice(category_data["brands"])
    title = generate_product_title(category, subcategory, brand)

    price_min, price_max = category_data["price_range"]
    price = round(random.uniform(price_min, price_max), 2)

    # Discount aléatoire (20% de chance)
    discount = random.choice([0, 0, 0, 0, 5, 10, 15, 20, 25, 30])

    # Rating et reviews (corrélation : produits chers = plus de reviews)
    base_reviews = int(price / 10) + random.randint(0, 100)
    reviews_count = max(0, base_reviews + random.randint(-50, 200))
    rating = round(random.uniform(2.5, 5.0), 1)

    # Stock (80% disponibles)
    stock = random.randint(0, 100) if random.random() < 0.8 else 0
    is_available = stock > 0

    # Tags
    tags = random.sample(category_data["tags"], k=random.randint(2, 5))

    # Colors et sizes (selon catégorie)
    colors = random.sample(COLORS, k=random.randint(1, 4)) if category in ["Fashion", "Home & Kitchen"] else []
    sizes = random.sample(SIZES, k=random.randint(2, 5)) if category == "Fashion" else []

    # Dates
    created_days_ago = random.randint(1, 365)
    created_at = datetime.now() - timedelta(days=created_days_ago)
    updated_at = created_at + timedelta(days=random.randint(0, created_days_ago))

    product = {
        "product_id": f"prod_{product_id:04d}",
        "title": title,
        "description": generate_description(title, category, tags),
        "brand": brand,
        "category": category,
        "subcategory": subcategory,
        "price": price,
        "currency": "EUR",
        "stock": stock,
        "rating": rating,
        "reviews_count": reviews_count,
        "tags": tags,
        "is_available": is_available,
        "discount_percent": discount,
        "created_at": created_at.isoformat(),
        "updated_at": updated_at.isoformat(),
        "weight_kg": round(random.uniform(0.1, 20.0), 2),
        "suggest": {
            "input": [title, brand],
            "weight": max(1, reviews_count)
        }
    }

    # Champs optionnels
    if colors:
        product["colors"] = colors
    if sizes:
        product["sizes"] = sizes

    return product


def bulk_index_products(products):
    """Indexe les produits via Bulk API"""
    bulk_data = []

    for product in products:
        # Action line
        bulk_data.append(json.dumps({
            "index": {
                "_index": INDEX_NAME,
                "_id": product["product_id"]
            }
        }))
        # Document line
        bulk_data.append(json.dumps(product))

    # Bulk request (NDJSON format)
    bulk_body = "\n".join(bulk_data) + "\n"

    headers = {"Content-Type": "application/x-ndjson"}
    response = requests.post(
        f"{ES_HOST}/_bulk",
        headers=headers,
        data=bulk_body
    )

    return response.json()


def print_statistics(products):
    """Affiche des statistiques sur le dataset généré"""
    print("\n" + "="*60)
    print("📊 STATISTIQUES DU DATASET")
    print("="*60)

    print(f"\nNombre total de produits : {len(products)}")

    # Par catégorie
    print("\nRépartition par catégorie :")
    categories_count = {}
    for p in products:
        cat = p["category"]
        categories_count[cat] = categories_count.get(cat, 0) + 1

    for cat, count in sorted(categories_count.items(), key=lambda x: x[1], reverse=True):
        print(f"  • {cat:<20} : {count:>3} produits")

    # Marques uniques
    brands = set(p["brand"] for p in products)
    print(f"\nMarques uniques : {len(brands)}")

    # Prix
    prices = [p["price"] for p in products]
    print(f"\nPrix :")
    print(f"  • Min  : {min(prices):.2f} EUR")
    print(f"  • Max  : {max(prices):.2f} EUR")
    print(f"  • Moy  : {sum(prices)/len(prices):.2f} EUR")

    # Rating
    ratings = [p["rating"] for p in products]
    print(f"\nNotes :")
    print(f"  • Min  : {min(ratings):.1f}/5.0")
    print(f"  • Max  : {max(ratings):.1f}/5.0")
    print(f"  • Moy  : {sum(ratings)/len(ratings):.1f}/5.0")

    # Disponibilité
    available = sum(1 for p in products if p["is_available"])
    print(f"\nDisponibilité :")
    print(f"  • En stock     : {available} ({available/len(products)*100:.1f}%)")
    print(f"  • Rupture      : {len(products)-available} ({(len(products)-available)/len(products)*100:.1f}%)")

    print("\n" + "="*60 + "\n")


def main():
    print("🚀 Génération du dataset e-commerce pour TP2")
    print(f"Target : {NUM_PRODUCTS} produits\n")

    # Génération des produits
    products = []
    product_id = 1

    # Répartition équilibrée entre catégories
    products_per_category = NUM_PRODUCTS // len(CATEGORIES)

    for category, category_data in CATEGORIES.items():
        print(f"Génération {category}... ", end="", flush=True)
        for _ in range(products_per_category):
            products.append(generate_product(product_id, category, category_data))
            product_id += 1
        print(f"✓ {products_per_category} produits")

    # Produits supplémentaires pour atteindre NUM_PRODUCTS
    remaining = NUM_PRODUCTS - len(products)
    if remaining > 0:
        print(f"Génération {remaining} produits supplémentaires... ", end="", flush=True)
        for _ in range(remaining):
            category = random.choice(list(CATEGORIES.keys()))
            products.append(generate_product(product_id, category, CATEGORIES[category]))
            product_id += 1
        print("✓")

    # Affichage statistiques
    print_statistics(products)

    # Indexation Bulk
    print(f"📤 Indexation dans Elasticsearch ({ES_HOST}/{INDEX_NAME})...")

    try:
        result = bulk_index_products(products)

        # Analyse des résultats
        if result.get("errors"):
            print("⚠️  Certains documents ont échoué :")
            error_count = 0
            for item in result.get("items", []):
                if "error" in item.get("index", {}):
                    error_count += 1
                    if error_count <= 5:  # Afficher max 5 erreurs
                        print(f"  • {item['index']['error']}")
            print(f"\nTotal erreurs : {error_count}/{len(products)}")
        else:
            print("✅ Tous les documents ont été indexés avec succès !")

        print(f"\nTemps d'indexation : {result.get('took', 0)} ms")
        print(f"Documents indexés  : {len([i for i in result.get('items', []) if i.get('index', {}).get('result') == 'created'])}")

    except requests.exceptions.ConnectionError:
        print("❌ ERREUR : Impossible de se connecter à Elasticsearch")
        print(f"Vérifiez que ES est démarré sur {ES_HOST}")
        print("\nPour tester : curl http://localhost:9200")
        return
    except Exception as e:
        print(f"❌ ERREUR : {e}")
        return

    # Vérification finale
    print("\n🔍 Vérification...")
    try:
        count_response = requests.get(f"{ES_HOST}/{INDEX_NAME}/_count")
        count = count_response.json().get("count", 0)
        print(f"✅ Index {INDEX_NAME} contient {count} documents")
    except:
        pass

    print("\n✨ Génération et indexation terminées !")
    print(f"\nCommandes utiles :")
    print(f"  • Compter documents : GET /{INDEX_NAME}/_count")
    print(f"  • Voir mapping      : GET /{INDEX_NAME}/_mapping")
    print(f"  • Recherche test    : GET /{INDEX_NAME}/_search?q=laptop")
    print()


if __name__ == "__main__":
    main()

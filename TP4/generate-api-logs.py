#!/usr/bin/env python3
"""
Générateur de logs JSON d'API REST réalistes
Simule une API e-commerce avec patterns de trafic réels
"""

import json
import random
import sys
from datetime import datetime, timedelta


# Endpoints réalistes d'une API e-commerce
ENDPOINTS = [
    # Produits (40% du trafic)
    {"path": "/api/v1/products", "method": "GET", "weight": 25, "avg_time": 45},
    {"path": "/api/v1/products/{id}", "method": "GET", "weight": 15, "avg_time": 30},
    {"path": "/api/v1/products/search", "method": "GET", "weight": 10, "avg_time": 120},
    {"path": "/api/v1/products/categories", "method": "GET", "weight": 5, "avg_time": 20},

    # Utilisateurs (20% du trafic)
    {"path": "/api/v1/users/me", "method": "GET", "weight": 8, "avg_time": 25},
    {"path": "/api/v1/users/{id}", "method": "GET", "weight": 5, "avg_time": 30},
    {"path": "/api/v1/users/login", "method": "POST", "weight": 4, "avg_time": 150},
    {"path": "/api/v1/users/logout", "method": "POST", "weight": 3, "avg_time": 20},

    # Panier (25% du trafic)
    {"path": "/api/v1/cart", "method": "GET", "weight": 10, "avg_time": 40},
    {"path": "/api/v1/cart/items", "method": "POST", "weight": 8, "avg_time": 60},
    {"path": "/api/v1/cart/items/{id}", "method": "DELETE", "weight": 4, "avg_time": 35},
    {"path": "/api/v1/cart/checkout", "method": "POST", "weight": 3, "avg_time": 250},

    # Commandes (10% du trafic)
    {"path": "/api/v1/orders", "method": "GET", "weight": 5, "avg_time": 80},
    {"path": "/api/v1/orders/{id}", "method": "GET", "weight": 3, "avg_time": 50},
    {"path": "/api/v1/orders", "method": "POST", "weight": 2, "avg_time": 300},

    # Autres (5% du trafic)
    {"path": "/api/v1/health", "method": "GET", "weight": 2, "avg_time": 5},
    {"path": "/api/v1/metrics", "method": "GET", "weight": 1, "avg_time": 15},
    {"path": "/api/v1/reviews/{product_id}", "method": "GET", "weight": 2, "avg_time": 70},
]

# Codes de statut HTTP avec distributions réalistes
STATUS_CODES = [
    (200, 75),  # 75% succès
    (201, 5),   # 5% créations
    (204, 3),   # 3% suppressions
    (400, 8),   # 8% bad request
    (401, 4),   # 4% non authentifié
    (403, 1),   # 1% interdit
    (404, 3),   # 3% non trouvé
    (500, 1),   # 1% erreur serveur
]

# User agents réalistes
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15",
    "Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15",
    "okhttp/4.9.0",  # Android app
    "Dart/2.19 (dart:io)",  # Flutter app
]

# IPs réalistes (mix de pays)
IP_POOLS = [
    "185.125.190.",  # France
    "104.21.45.",    # USA
    "172.67.132.",   # Cloudflare
    "151.101.2.",    # Fastly CDN
    "13.107.21.",    # Azure
]


def generate_ip():
    """Génère une IP réaliste"""
    pool = random.choice(IP_POOLS)
    return pool + str(random.randint(1, 254))


def weighted_choice(items):
    """Sélection pondérée"""
    weights = [item[1] for item in items]
    return random.choices([item[0] for item in items], weights=weights)[0]


def generate_log(base_time, offset_seconds):
    """Génère un log JSON réaliste"""

    # Sélectionner endpoint avec pondération
    endpoint_weights = [(ep, ep["weight"]) for ep in ENDPOINTS]
    endpoint = weighted_choice(endpoint_weights)

    # Remplacer {id} par un vrai ID
    path = endpoint["path"]
    if "{id}" in path:
        path = path.replace("{id}", str(random.randint(1, 10000)))
    if "{product_id}" in path:
        path = path.replace("{product_id}", str(random.randint(1, 100)))

    # Statut HTTP
    status = weighted_choice(STATUS_CODES)

    # Temps de réponse (variation autour de la moyenne)
    base_time_ms = endpoint["avg_time"]
    response_time = max(5, int(random.gauss(base_time_ms, base_time_ms * 0.3)))

    # Erreurs ont des temps de réponse différents
    if status >= 500:
        response_time = random.randint(1000, 5000)  # Timeout-like
    elif status >= 400:
        response_time = random.randint(10, 50)  # Validation rapide

    # Timestamp
    timestamp = (base_time + timedelta(seconds=offset_seconds)).isoformat() + "Z"

    # Construire le log
    log = {
        "timestamp": timestamp,
        "level": "INFO" if status < 400 else ("WARN" if status < 500 else "ERROR"),
        "service": "api-gateway",
        "environment": "production",
        "request": {
            "method": endpoint["method"],
            "endpoint": path,
            "ip": generate_ip(),
            "user_agent": random.choice(USER_AGENTS),
        },
        "response": {
            "status": status,
            "time_ms": response_time,
        }
    }

    # Ajouter des métadonnées pour certains endpoints
    if "user" in path.lower() and status == 200:
        log["user_id"] = f"user_{random.randint(1000, 9999)}"

    if endpoint["method"] == "POST" and status in [200, 201]:
        log["request"]["body_size"] = random.randint(100, 5000)

    if status >= 400:
        log["error"] = {
            "code": f"ERR_{status}",
            "message": get_error_message(status)
        }

    return log


def get_error_message(status):
    """Retourne un message d'erreur réaliste"""
    messages = {
        400: "Invalid request parameters",
        401: "Authentication required",
        403: "Insufficient permissions",
        404: "Resource not found",
        500: "Internal server error",
    }
    return messages.get(status, "Unknown error")


def main():
    """Génère N logs JSON"""
    num_logs = int(sys.argv[1]) if len(sys.argv) > 1 else 1000

    print(f"🔄 Génération de {num_logs} logs JSON d'API...", file=sys.stderr)

    base_time = datetime.now() - timedelta(hours=24)

    # Générer avec une distribution temporelle réaliste
    # Plus de trafic entre 9h-18h
    for i in range(num_logs):
        # Temps entre requêtes: 1-10 secondes (pic aux heures de bureau)
        hour = (base_time.hour + i // 100) % 24
        if 9 <= hour <= 18:
            interval = random.uniform(0.1, 2)  # Trafic dense
        else:
            interval = random.uniform(1, 10)   # Trafic léger

        offset = i * interval

        log = generate_log(base_time, offset)
        print(json.dumps(log, ensure_ascii=False))

    print(f"✅ {num_logs} logs générés", file=sys.stderr)


if __name__ == "__main__":
    main()

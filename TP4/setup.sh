#!/bin/bash
# Script de setup complet pour le Chapitre 4 - TP1
# Télécharge les datasets, génère les certificats et lance le stack

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "🚀 Setup du Chapitre 4 - TP1: Ingestion et Sécurité"
echo ""

# Couleurs pour l'affichage
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Fonction de log
log_step() {
    echo -e "${BLUE}▶ $1${NC}"
}

log_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

log_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

# Étape 1: Vérifier les prérequis
log_step "Vérification des prérequis..."

if ! command -v docker &> /dev/null; then
    echo "❌ Docker n'est pas installé"
    exit 1
fi

if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose n'est pas installé"
    exit 1
fi

log_success "Docker et Docker Compose sont installés"

# Vérifier la RAM disponible (minimum 8GB recommandé)
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    total_ram=$(sysctl -n hw.memsize)
    total_ram_gb=$((total_ram / 1024 / 1024 / 1024))
    if [ $total_ram_gb -lt 8 ]; then
        log_warning "Seulement ${total_ram_gb}GB de RAM détectés. Minimum 8GB recommandé."
    fi
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    # Linux
    total_ram=$(free -g | awk '/^Mem:/{print $2}')
    if [ $total_ram -lt 8 ]; then
        log_warning "Seulement ${total_ram}GB de RAM détectés. Minimum 8GB recommandé."
    fi
fi

echo ""

# Étape 2: Créer les répertoires nécessaires
log_step "Création des répertoires..."

mkdir -p certs
mkdir -p logs
mkdir -p logstash/data
mkdir -p logstash/pipeline

log_success "Répertoires créés"
echo ""

# Étape 3: Générer les certificats TLS
log_step "Génération des certificats TLS..."

if [ ! -f "certs/ca-cert.pem" ]; then
    chmod +x scripts/generate-certs.sh
    ./scripts/generate-certs.sh
    log_success "Certificats générés"
else
    log_warning "Certificats déjà existants, skip"
fi
echo ""

# Étape 4: Télécharger les datasets
log_step "Téléchargement des datasets..."

# NASA Logs
if [ ! -f "logstash/data/apache-nasa-sample.log" ]; then
    chmod +x scripts/download-nasa-logs.sh
    ./scripts/download-nasa-logs.sh
else
    log_warning "NASA logs déjà téléchargés, skip"
fi

# Products CSV
if [ ! -f "logstash/data/products.csv" ]; then
    chmod +x scripts/download-products-csv.sh
    ./scripts/download-products-csv.sh
else
    log_warning "Products CSV déjà existant, skip"
fi

# API Logs JSON
if [ ! -f "logstash/data/api-logs.json" ]; then
    log_step "Génération de 5000 logs API JSON..."
    chmod +x scripts/generate-api-logs.py
    ./scripts/generate-api-logs.py 5000 > logstash/data/api-logs.json 2>/dev/null
    log_success "Logs API générés"
else
    log_warning "API logs déjà existants, skip"
fi

echo ""

# Étape 5: Vérifier les fichiers de données
log_step "Vérification des fichiers de données..."

echo ""
echo "📁 Fichiers de données:"
ls -lh logstash/data/ | grep -v "^total" | awk '{print "  - " $9 " (" $5 ")"}'
echo ""

# Étape 6: Lancer le stack Docker
log_step "Lancement du stack Docker Compose..."

echo ""
echo "Démarrage de:"
echo "  - Elasticsearch (HTTPS sur port 9200)"
echo "  - Kibana (HTTP sur port 5601)"
echo "  - Logstash (monitoring sur port 9600)"
echo "  - Filebeat"
echo ""

docker-compose up -d

log_success "Stack Docker lancé"
echo ""

# Étape 7: Attendre que les services soient prêts
log_step "Attente du démarrage des services (peut prendre 1-2 minutes)..."

echo ""
echo -n "Elasticsearch: "
max_attempts=60
attempt=0
while ! curl -sk -u elastic:changeme123 https://localhost:9200/_cluster/health &>/dev/null; do
    if [ $attempt -ge $max_attempts ]; then
        echo ""
        echo "❌ Timeout: Elasticsearch ne répond pas"
        echo "Vérifiez les logs: docker logs es01"
        exit 1
    fi
    echo -n "."
    sleep 2
    ((attempt++))
done
echo " ✅ Ready"

echo -n "Kibana: "
attempt=0
while ! curl -sf http://localhost:5601/api/status &>/dev/null; do
    if [ $attempt -ge $max_attempts ]; then
        echo ""
        echo "❌ Timeout: Kibana ne répond pas"
        echo "Vérifiez les logs: docker logs kibana"
        exit 1
    fi
    echo -n "."
    sleep 2
    ((attempt++))
done
echo " ✅ Ready"

echo -n "Logstash: "
attempt=0
while ! curl -sf http://localhost:9600/?pretty &>/dev/null; do
    if [ $attempt -ge $max_attempts ]; then
        echo ""
        echo "❌ Timeout: Logstash ne répond pas"
        echo "Vérifiez les logs: docker logs logstash"
        exit 1
    fi
    echo -n "."
    sleep 2
    ((attempt++))
done
echo " ✅ Ready"

echo ""
log_success "Tous les services sont opérationnels"
echo ""

# Étape 8: Attendre l'ingestion des données
log_step "Attente de l'ingestion des données (30 secondes)..."
sleep 30

# Étape 9: Vérifier les index créés
log_step "Vérification des index créés..."

echo ""
curl -sk -u elastic:changeme123 https://localhost:9200/_cat/indices?v
echo ""

# Compter les documents
echo "📊 Nombre de documents par index:"
for index in products-csv "api-logs-*" "nasa-logs-*"; do
    count=$(curl -sk -u elastic:changeme123 "https://localhost:9200/_cat/count/$index?h=count" 2>/dev/null | tr -d '[:space:]')
    if [ ! -z "$count" ] && [ "$count" != "0" ]; then
        echo "  - $index: $count documents"
    fi
done
echo ""

# Récapitulatif
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
log_success "Setup terminé avec succès ! 🎉"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📍 Accès aux services:"
echo ""
echo "  🔍 Elasticsearch: https://localhost:9200"
echo "     User: elastic"
echo "     Password: changeme123"
echo ""
echo "  📊 Kibana: http://localhost:5601"
echo "     User: elastic"
echo "     Password: changeme123"
echo ""
echo "  🔧 Logstash API: http://localhost:9600"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📝 Commandes utiles:"
echo ""
echo "  # Voir les logs Logstash"
echo "  docker logs -f logstash"
echo ""
echo "  # Lister les index"
echo "  curl -k -u elastic:changeme123 https://localhost:9200/_cat/indices?v"
echo ""
echo "  # Arrêter le stack"
echo "  docker-compose down"
echo ""
echo "  # Supprimer toutes les données"
echo "  docker-compose down -v"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📚 Documentation:"
echo "  - TP1: tp1.md"
echo "  - Correction: tp1-correction.md"
echo "  - Datasets: DATA-SOURCES.md"
echo ""
echo "🚀 Vous pouvez maintenant commencer le TP !"
echo ""

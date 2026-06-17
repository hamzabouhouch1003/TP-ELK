#!/bin/bash
# Téléchargement et préparation des NASA HTTP Logs
# Dataset: NASA-HTTP (Jul 95) - 1.8M lignes de logs Apache réels
# Source: http://ita.ee.lbl.gov/html/contrib/NASA-HTTP.html

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_DIR="$SCRIPT_DIR/../logstash/data"
mkdir -p "$DATA_DIR"

echo "📥 Téléchargement des NASA HTTP Logs..."
echo ""
echo "Source: NASA Kennedy Space Center WWW server"
echo "Période: Juillet 1995 (2 fichiers)"
echo "Taille: ~200MB compressés, ~1.8M lignes"
echo ""

# URLs des datasets originaux
NASA_JUL_URL="ftp://ita.ee.lbl.gov/traces/NASA_access_log_Jul95.gz"
NASA_AUG_URL="ftp://ita.ee.lbl.gov/traces/NASA_access_log_Aug95.gz"

# Alternative HTTP (miroir)
NASA_JUL_HTTP="https://www.cs.duke.edu/courses/cps216/spring02/NASA_access_log_Jul95.gz"

cd "$DATA_DIR"

# Télécharger Juillet 1995 (1,569,898 lignes)
if [ ! -f "NASA_access_log_Jul95.gz" ]; then
    echo "⬇️  Téléchargement NASA_access_log_Jul95.gz (~20MB)..."

    # Essayer FTP d'abord, sinon HTTP miroir
    if ! curl -f -o NASA_access_log_Jul95.gz "$NASA_JUL_URL" 2>/dev/null; then
        echo "⚠️  FTP non disponible, utilisation du miroir HTTP..."
        curl -L -o NASA_access_log_Jul95.gz "$NASA_JUL_HTTP"
    fi

    echo "✅ Téléchargement terminé"
else
    echo "✅ NASA_access_log_Jul95.gz déjà présent"
fi

# Décompresser
if [ ! -f "apache-nasa.log" ]; then
    echo "📦 Décompression..."
    gunzip -c NASA_access_log_Jul95.gz > apache-nasa.log
    echo "✅ Décompression terminée: apache-nasa.log ($(wc -l < apache-nasa.log | xargs) lignes)"
else
    echo "✅ apache-nasa.log déjà présent ($(wc -l < apache-nasa.log | xargs) lignes)"
fi

# Créer un échantillon pour tests rapides (10k lignes)
if [ ! -f "apache-nasa-sample.log" ]; then
    echo "🔬 Création d'un échantillon (10,000 lignes)..."
    head -n 10000 apache-nasa.log > apache-nasa-sample.log
    echo "✅ Échantillon créé: apache-nasa-sample.log"
else
    echo "✅ apache-nasa-sample.log déjà présent"
fi

echo ""
echo "📊 Statistiques:"
echo "  - Fichier complet : $(wc -l < apache-nasa.log | xargs) lignes (~200MB)"
echo "  - Échantillon     : $(wc -l < apache-nasa-sample.log | xargs) lignes (~1.2MB)"
echo ""
echo "📁 Fichiers créés dans: $DATA_DIR"
ls -lh "$DATA_DIR"/apache-nasa*.log 2>/dev/null || true
echo ""

# Afficher quelques exemples
echo "📄 Exemple de lignes (format Combined Log Format):"
echo ""
head -n 5 apache-nasa.log | sed 's/^/  /'
echo ""

echo "✅ Téléchargement terminé !"
echo ""
echo "📝 Prochaines étapes:"
echo "  1. Utiliser apache-nasa-sample.log pour tester le pipeline Logstash"
echo "  2. Une fois validé, passer à apache-nasa.log complet"
echo "  3. Le pipeline grok COMBINEDAPACHELOG parsera automatiquement ces logs"
echo ""
echo "💡 Format des logs:"
echo "   host ident authuser date request status bytes referrer user_agent"
echo ""

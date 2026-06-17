#!/bin/bash
export MSYS_NO_PATHCONV=1

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CERTS_DIR="$SCRIPT_DIR/../certs"
mkdir -p "$CERTS_DIR"

echo "🔐 Génération des certificats TLS pour Elasticsearch..."

# 1. Générer la clé CA
echo "📜 Création du CA (Certificate Authority)..."
openssl genrsa -out "$CERTS_DIR/ca-key.pem" 4096

openssl req -new -x509 -days 3650 -key "$CERTS_DIR/ca-key.pem" \
  -out "$CERTS_DIR/ca-cert.pem" \
  -subj "/C=FR/ST=IDF/L=Paris/O=ISITECH/OU=ELK/CN=Elasticsearch CA"

# 2. Générer la clé du nœud
echo "📜 Création du certificat nœud..."
openssl genrsa -out "$CERTS_DIR/es01-key.pem" 4096

openssl req -new -key "$CERTS_DIR/es01-key.pem" \
  -out "$CERTS_DIR/es01-csr.pem" \
  -subj "/C=FR/ST=IDF/L=Paris/O=ISITECH/OU=ELK/CN=es01"

# 3. Créer le fichier d'extensions SAN (pas de process substitution)
cat > "$CERTS_DIR/es01-ext.cnf" <<EOF
subjectAltName=DNS:es01,DNS:localhost,IP:127.0.0.1
EOF

# 4. Signer le certificat
echo "✍️  Signature avec le CA..."
openssl x509 -req -days 3650 \
  -in "$CERTS_DIR/es01-csr.pem" \
  -CA "$CERTS_DIR/ca-cert.pem" \
  -CAkey "$CERTS_DIR/ca-key.pem" \
  -CAcreateserial \
  -extfile "$CERTS_DIR/es01-ext.cnf" \
  -out "$CERTS_DIR/es01-cert.pem"

# 5. Nettoyer les fichiers temporaires
rm -f "$CERTS_DIR/es01-csr.pem" "$CERTS_DIR/es01-ext.cnf"

echo "✅ Certificats générés dans $CERTS_DIR"
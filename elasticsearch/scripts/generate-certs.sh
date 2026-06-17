#!/bin/bash
# Génération de certificats auto-signés pour Elasticsearch
# Usage: ./generate-certs.sh

set -e

CERT_DIR="../certs"
mkdir -p $CERT_DIR

echo "🔐 Génération des certificats TLS pour Elasticsearch..."

# CA Certificate
echo "📜 Création du CA (Certificate Authority)..."
openssl genrsa -out $CERT_DIR/ca-key.pem 4096
openssl req -new -x509 -days 3650 -key $CERT_DIR/ca-key.pem \
  -sha256 -out $CERT_DIR/ca-cert.pem \
  -subj "/C=FR/ST=IDF/L=Paris/O=ISITECH/OU=ELK/CN=Elasticsearch CA"

# Node Certificate
echo "📜 Création du certificat nœud..."
openssl genrsa -out $CERT_DIR/node-key.pem 4096
openssl req -new -key $CERT_DIR/node-key.pem \
  -out $CERT_DIR/node-csr.pem \
  -subj "/C=FR/ST=IDF/L=Paris/O=ISITECH/OU=ELK/CN=es01"

# Sign with CA
echo "✍️  Signature avec le CA..."
openssl x509 -req -days 3650 -in $CERT_DIR/node-csr.pem \
  -CA $CERT_DIR/ca-cert.pem -CAkey $CERT_DIR/ca-key.pem \
  -CAcreateserial -out $CERT_DIR/node-cert.pem \
  -extfile <(echo "subjectAltName=DNS:es01,DNS:localhost,IP:127.0.0.1")

# Set permissions
chmod 644 $CERT_DIR/*.pem
chmod 600 $CERT_DIR/*-key.pem

echo ""
echo "✅ Certificats générés dans $CERT_DIR"
echo ""
echo "Fichiers créés:"
echo "  - ca-cert.pem          (CA public)"
echo "  - ca-key.pem           (CA private)"
echo "  - node-cert.pem        (Node public)"
echo "  - node-key.pem         (Node private)"
echo ""
echo "Pour vérifier:"
echo "  openssl x509 -in $CERT_DIR/node-cert.pem -text -noout"

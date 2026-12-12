#!/usr/bin/env bash
set -euo pipefail

DOMAIN="mapadegcs.gabrielcjr.website"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

echo "==> Verificando DNS para ${DOMAIN}..."
RESOLVED_IP=$(dig +short @8.8.8.8 "$DOMAIN" A | tail -n 1 || true)
if [ -z "$RESOLVED_IP" ]; then
    echo "ERRO: O registro DNS A para ${DOMAIN} ainda não foi publicado/propagado."
    echo "Aponte ${DOMAIN} para 144.22.149.93 no provedor DNS e execute este script novamente."
    exit 1
fi
echo "==> DNS resolvido: ${DOMAIN} -> ${RESOLVED_IP}"

sudo mkdir -p /var/www/certbot
sudo certbot certonly --webroot -w /var/www/certbot -d "$DOMAIN" --non-interactive --agree-tos

sudo cp "${PROJECT_DIR}/deploy/nginx.conf" "/etc/nginx/sites-available/${DOMAIN}"
sudo ln -sf "/etc/nginx/sites-available/${DOMAIN}" "/etc/nginx/sites-enabled/${DOMAIN}"
sudo nginx -t && sudo systemctl reload nginx
echo "==> HTTPS Let's Encrypt ativado com sucesso para https://${DOMAIN}/"

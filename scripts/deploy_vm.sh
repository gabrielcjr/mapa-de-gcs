#!/usr/bin/env bash
# ==============================================================================
# Deploy Automatizado na VM Oracle (K3s + PostgreSQL StatefulSet + Nginx)
# Uso na VM: ./scripts/deploy_vm.sh
# ==============================================================================
set -euo pipefail

DB_NAME="${POSTGRES_DB:-mapa_de_gcs}"
DB_USER="${POSTGRES_USER:-gcmaps}"
IMAGE_TAG="${IMAGE_TAG:-gacarneirojrx/mapa-de-gcs:latest}"
DOMAIN="mapadegcs.gabrielcjr.website"

echo "==> [1/5] Construindo imagem de produção '${IMAGE_TAG}'..."
docker build -t "$IMAGE_TAG" .

echo "==> [2/5] Importando imagem no containerd do K3s..."
docker save "$IMAGE_TAG" | sudo k3s ctr images import -

echo "==> [3/5] Garantindo Namespace e Secret no K3s..."
kubectl create namespace gcmaps --dry-run=client -o yaml | kubectl apply -f -

if ! kubectl -n gcmaps get secret gcmaps-secret >/dev/null 2>&1; then
    DB_PASS="${POSTGRES_PASSWORD:-$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')}"
    SECRET_KEY_VAL="${SECRET_KEY:-$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')}"
    kubectl -n gcmaps create secret generic gcmaps-secret \
        --from-literal=DEBUG="False" \
        --from-literal=USE_SQLITE="False" \
        --from-literal=SECRET_KEY="$SECRET_KEY_VAL" \
        --from-literal=ALLOWED_HOSTS="localhost,127.0.0.1,${DOMAIN}" \
        --from-literal=CSRF_TRUSTED_ORIGINS="https://${DOMAIN},http://${DOMAIN}" \
        --from-literal=POSTGRES_HOST="postgres" \
        --from-literal=POSTGRES_PORT="5432" \
        --from-literal=POSTGRES_DB="$DB_NAME" \
        --from-literal=POSTGRES_USER="$DB_USER" \
        --from-literal=POSTGRES_PASSWORD="$DB_PASS" \
        --from-literal=CARTO_API_KEY="${CARTO_API_KEY:-}"
else
    echo "==> Secret 'gcmaps-secret' já existe (preservando credenciais do PostgreSQL)."
fi

echo "==> [4/5] Aplicando manifestos K3s e aguardando rollout..."
kubectl apply -f k8s/gcmaps.yaml
kubectl -n gcmaps rollout status statefulset/postgres --timeout=180s
kubectl -n gcmaps rollout restart deployment/web
kubectl -n gcmaps rollout status deployment/web --timeout=180s

echo "==> [5/5] Verificando healthcheck via NodePort 30095..."
curl -fsS -H "Host: ${DOMAIN}" http://127.0.0.1:30095/healthz/ && echo ""

if [ -f "/etc/letsencrypt/live/${DOMAIN}/fullchain.pem" ] && [ -d /etc/nginx/sites-available ]; then
    sudo cp deploy/nginx.conf "/etc/nginx/sites-available/${DOMAIN}"
    sudo ln -sf "/etc/nginx/sites-available/${DOMAIN}" "/etc/nginx/sites-enabled/${DOMAIN}"
    sudo nginx -t && sudo systemctl reload nginx
    echo "Nginx recarregado com sucesso para https://${DOMAIN}!"
else
    echo "K3s atualizado! Para emitir/ativar TLS Let's Encrypt após o registro DNS A propagar, rode ./scripts/ativar_ssl_letsencrypt.sh"
fi

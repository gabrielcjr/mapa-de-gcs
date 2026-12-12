# Mapa de GCs (`GC Maps`) — Feira de Santana (BA) e Região

Plataforma interativa web e **Modo Totem** inspirada no **GC Maps**, construída para conectar pessoas a **Grupos de Crescimento (GCs)** em **Feira de Santana**, **São Gonçalo dos Campos** e **Conceição do Jacuípe**.

- **Produção**: [https://mapadegcs.gabrielcjr.website](https://mapadegcs.gabrielcjr.website)
- **Repositório**: [https://github.com/gabrielcjr/mapa-de-gcs](https://github.com/gabrielcjr/mapa-de-gcs)

## Principais Funcionalidades

- **Interface Dark + Laranja Vibrante (Web & Totem)**:
  - Sidebar com headline *“GENTE DE VERDADE, VIDA EM COMUM.”*, contadores em tempo real (`GCs`, `Bairros`, `Cidades`), lista rolável de categorias (`Para Todos`, `Casais`, `Jovens`, `Mulheres`, `Homens`, `Adolescentes`) e CTA **“QUERO CONHECER UM GC”**.
  - Canvas **Leaflet + CARTO Dark Matter** com pinos luminosos pulsantes, selo flutuante da categoria ativa e faixa contínua interativa de bairros na base do mapa.
  - **Modo Totem (`?totem=1` ou botão `Totem`)**: oculta links administrativos, amplia área de toque e reinicia filtros automaticamente após 90 segundos de inatividade.
- **Busca Inteligente “Perto de Mim”**:
  - Localização por **GPS** (`navigator.geolocation`), **CEP** (`440xx-xxx`, `44330-000`, `44245-000`) ou **Bairro** com ordenação Haversine offline.
- **Fluxo “Quero Conhecer um GC” (HTMX) + LGPD**:
  - Modal instantâneo que registra o interesse com consentimento LGPD explícito, bloqueia a inclusão acidental de CPFs nos campos públicos e sugere GCs compatíveis com link direto de WhatsApp.
  - **Proteção aos lares anfitriões**: o campo `endereco_privado` é visível exclusivamente no Painel Gestor e Django Admin (`is_staff=True`) e nunca é retornado no HTML ou JSON públicos.
- **Painel Gestor Administrativo (`/painel/`)**:
  - Dashboard com métricas de GCs e fila de acolhimento, CRUD de GCs com mini-mapa interativo para marcação de latitude/longitude, gestão de categorias e atualização de status dos interessados.

## Stack Tecnológica

- **Backend**: Python 3.14 + Django 6.1.2 + Gunicorn + WhiteNoise + Psycopg 3
- **Banco de Dados**: SQLite (dev/testes) ou PostgreSQL 18 (Docker / K3s)
- **Frontend**: Django Templates + Tailwind CSS v4 (`@tailwindcss/cli`) + HTMX 2 + Leaflet 1.9
- **Testes & Qualidade**: `pytest` + `pytest-django` + `pytest-xdist` + `flake8` + `black` + `isort`
- **Infraestrutura**: Dockerfile multi-stage + `docker-compose.yml` + K3s (`k8s/gcmaps.yaml`, NodePort `30095`) + Nginx (`deploy/nginx.conf`)

## Execução Local

```bash
# 1. Ativar ambiente virtual e instalar dependências
source .venv/bin/activate
pip install -r requirements.txt
npm install && npm run build:css

# 2. Configurar ambiente local (.env com USE_SQLITE=True)
cp .env.sample .env

# 3. Migrar banco, popular GCs de Feira de Santana e criar admin
python manage.py migrate
python manage.py seed_gcs_feira
python manage.py createsuperuser

# 4. Iniciar servidor
python manage.py runserver 0.0.0.0:8000
```

## Testes Automatizados e Linting

```bash
pytest -v
flake8 .
black --check . --config pyproject.toml
isort --check-only . --settings-file pyproject.toml
```

## Deploy na Máquina Virtual (K3s + PostgreSQL StatefulSet + Nginx)

```bash
./scripts/deploy_vm.sh
# Após publicar o registro DNS A -> 144.22.149.93:
./scripts/ativar_ssl_letsencrypt.sh
```

O script constrói a imagem Docker multi-stage, importa no `k3s`, aplica `k8s/gcmaps.yaml` (namespace `gcmaps`, `NodePort 30095`, banco PostgreSQL 18 em `StatefulSet`), valida `/healthz/` e configura `deploy/nginx.conf` para `https://mapadegcs.gabrielcjr.website`.

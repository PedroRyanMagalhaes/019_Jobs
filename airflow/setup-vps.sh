#!/usr/bin/env bash
# ============================================================================
# Sobe o Airflow do 019 Jobs na VPS. Pode rodar de novo sem medo: não
# sobrescreve segredos que já existem no airflow/.env.
#
# Uso (na VPS, com o repo em /opt/019jobs e o .env do APP já na raiz):
#   cd /opt/019jobs/airflow && bash setup-vps.sh
# ============================================================================
set -euo pipefail
cd "$(dirname "$0")"

# --- 0) Pré-checagens -------------------------------------------------------
command -v docker >/dev/null || { echo "❌ Docker não instalado (curl -fsSL https://get.docker.com | sh)"; exit 1; }
docker compose version >/dev/null || { echo "❌ Falta o plugin 'docker compose' v2"; exit 1; }
[ -f ../.env ] || { echo "❌ Falta o .env do APP em $(cd .. && pwd)/.env (Supabase, Gemini, Resend, ENV)"; exit 1; }
grep -q '^ENV=' ../.env && echo "ℹ️  .env do app: $(grep '^ENV=' ../.env)"

echo "ℹ️  Memória disponível:"; free -h | sed -n 1,2p

# --- 1) .env da infra (gera só o que estiver vazio) --------------------------
[ -f .env ] || cp .env.example .env

definir() {  # definir CHAVE VALOR -> só preenche se estiver vazio
    local chave="$1" valor="$2"
    if grep -qE "^${chave}=.+" .env; then return; fi
    if grep -qE "^${chave}=" .env; then
        sed -i "s|^${chave}=.*|${chave}=${valor}|" .env
    else
        echo "${chave}=${valor}" >> .env
    fi
    echo "  gerado: ${chave}"
}

sed -i "s|^AIRFLOW_UID=.*|AIRFLOW_UID=$(id -u)|" .env
definir FERNET_KEY "$(python3 -c 'import base64,os;print(base64.urlsafe_b64encode(os.urandom(32)).decode())')"
definir JWT_SECRET "$(openssl rand -hex 32)"
definir POSTGRES_PASSWORD "$(openssl rand -hex 16)"
definir AIRFLOW_ADMIN_PASSWORD "$(openssl rand -base64 18 | tr -d '/+=')"
chmod 600 .env

# --- 2) Pastas montadas com o dono certo ------------------------------------
mkdir -p logs config dags
sudo chown -R "$(id -u)":0 logs config 2>/dev/null || true

# --- 3) Build + init + subida -----------------------------------------------
docker compose build
docker compose up airflow-init
docker compose up -d

# --- 4) Verificações ---------------------------------------------------------
echo "⏳ aguardando o dag-processor registrar a DAG..."
sleep 60
docker compose ps
docker compose run --rm airflow-cli airflow dags list-import-errors || true
docker compose run --rm airflow-cli airflow dags list | grep 019jobs || echo "⚠️  DAG ainda não apareceu (o parse roda a cada 5 min)"
docker stats --no-stream

echo
echo "✅ Pronto. Login da UI: $(grep '^AIRFLOW_ADMIN_USER=' .env | cut -d= -f2) / senha em airflow/.env (AIRFLOW_ADMIN_PASSWORD)"
echo "   Acesse da sua máquina:  ssh -L 8080:localhost:8080 usuario@vps  ->  http://localhost:8080"
echo "   A DAG nasce PAUSADA: dispare 1x na mão (Trigger), confira e depois ligue o toggle."

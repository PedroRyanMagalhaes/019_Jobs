# Imagem do Airflow + Playwright/Chromium para rodar os scrapers do 019jobs.
#
# Por que estender a imagem em vez de usar _PIP_ADDITIONAL_REQUIREMENTS no compose?
# Porque aquela variável reinstala tudo a CADA start do container (lento e frágil).
# Construindo a imagem uma vez, o start é instantâneo.
FROM apache/airflow:3.3.2

# ---------------------------------------------------------------------------
# 1) Pacotes de sistema (precisa de root)
#    git: gerar_pagina.py faz git add/commit/push do docs/index.html
# ---------------------------------------------------------------------------
USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

# O repositório fica montado como volume, com dono diferente do usuário do
# container. Sem isso o git recusa a operar ("dubious ownership").
RUN git config --system --add safe.directory /opt/019jobs

# ---------------------------------------------------------------------------
# 2) Dependências Python (como usuário airflow — a imagem proíbe pip como root)
# ---------------------------------------------------------------------------
USER airflow
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# ---------------------------------------------------------------------------
# 3) Chromium do Playwright
#    PLAYWRIGHT_BROWSERS_PATH fixa o browser num caminho absoluto. Sem isso ele
#    iria pra ~/.cache do usuário airflow, e o compose roda o container com
#    OUTRO uid (AIRFLOW_UID) — que não acharia o browser.
# ---------------------------------------------------------------------------
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

USER root
# `--with-deps` deixa o próprio Playwright escolher os pacotes apt certos para
# esta distro, em vez de a gente chutar uma lista de libs que muda entre versões.
# O PYTHONPATH é descoberto em runtime porque o pip instalou no site-packages do
# usuário airflow, que o root não vê por padrão.
RUN set -eux; \
    SITE="$(ls -d /home/airflow/.local/lib/python*/site-packages)"; \
    PYTHONPATH="$SITE" python -m playwright install --with-deps chromium; \
    chmod -R a+rX /ms-playwright; \
    rm -rf /var/lib/apt/lists/*

USER airflow

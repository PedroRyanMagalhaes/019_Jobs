# 019 Jobs no Airflow — guia de deploy e aprendizado

Guia da migração do `app.py` para uma DAG do Airflow 3.3.2 rodando numa VPS
de 4GB que **já hospeda outras coisas**.

---

## 1. Por que Airflow aqui (e o que muda de verdade)

Hoje o `app.py` é um `main()` sequencial. Isso significa:

| Problema hoje | Com a DAG |
|---|---|
| Scraper da Bosch quebra → você só descobre olhando o terminal | Task fica vermelha na UI, com o traceback guardado |
| Sem retry: falha de rede perde a empresa do dia | `retries=2` por scraper, automático |
| Não existe histórico: "quando a Dell parou de funcionar?" | Toda execução fica no metadata DB |
| Um scraper travado pendura o processo pra sempre | `execution_timeout=8min` mata e segue |
| Falha de scraper **apaga vagas boas** (ver §7) | `trigger_rule` protege os dados |
| Pra rodar de novo, roda tudo do zero | Clear numa task só e o pipeline retoma dali |

---

## 2. Os 4 conceitos que você precisa pra ler essa DAG

- **DAG** — o desenho do pipeline (tarefas + ordem). É o arquivo
  `dags/pipeline_019jobs.py`. Ele é só a *declaração*; não executa nada quando
  o Airflow o lê.
- **Task** — uma unidade de trabalho com retry, timeout e log próprios. Aqui:
  1 por scraper, 1 pro funil, 1 pra página, 1 pra newsletter.
- **Scheduler** — o processo que olha o relógio, decide o que rodar e executa.
- **Metadata DB** — o Postgres que guarda o histórico. Não confundir com o
  Supabase: o Supabase tem as *vagas*, o Postgres do Airflow tem as *execuções*.

Duas coisas que economizam muita dor:

**XCom** é como tasks trocam dados. É uma coluna no Postgres do Airflow, **não
um datastore**. Por isso a task `raspar` devolve só `{nome, coletadas, novas}` —
as vagas em si vão direto pro Supabase.

**Imports dentro da função.** Note que `from src.database import database` está
*dentro* das tasks, não no topo do arquivo. O topo do arquivo é reexecutado a
cada parse da DAG (a cada 5min aqui). Se o Playwright e os 25 scrapers fossem
importados lá, você pagaria esse custo de RAM sem parar. É a otimização mais
importante de DAG que existe.

---

## 3. Footprint real na VPS

O `docker-compose.yaml` oficial do Airflow usa CeleryExecutor e sobe Redis +
worker + triggerer — aí sim passa de 3GB. O nosso corta isso:

| Container | Teto (`mem_limit`) | Uso real parado |
|---|---|---|
| postgres | 256 MB | ~90 MB |
| airflow-apiserver | 400 MB | ~230 MB |
| airflow-scheduler | 1200 MB | ~300 MB |
| airflow-dag-processor | 400 MB | ~250 MB |
| **Total** | **~2,2 GB de teto** | **~870 MB parado** |

Durante o scraping sobe ~500 MB (um Chromium), dentro do container do
scheduler. **No LocalExecutor as tasks rodam como subprocessos do scheduler** —
é por isso que só ele tem teto alto.

O `mem_limit` é **teto, não reserva**: o Docker não tira essa RAM dos seus
outros serviços, só impede o Airflow de passar dali. Se passar, o container é
reiniciado em vez de o kernel matar outra coisa sua.

O que garante 1 Chromium por vez é o **pool** `scrapers`, com 1 slot. Os 25
scrapers entram na fila. Quando confirmar que tem folga, suba pra 2 em
`Admin > Pools` na UI — sem mexer em código.

---

## 4. Deploy na VPS

### 4.1 Pré-requisitos

```bash
# Docker + plugin do compose
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER   # relogue depois disso
docker compose version          # precisa ser v2.x
```

Confirme a folga de RAM antes de subir:

```bash
free -h
```

Se `available` estiver abaixo de ~1,5 GB, crie swap primeiro (barato e evita
OOM kill durante o build da imagem, que é a parte mais pesada):

```bash
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

### 4.2 Clonar e configurar

```bash
git clone <seu-repo> /opt/019jobs
cd /opt/019jobs
```

Crie o `.env` **do app** na raiz (Supabase, Gemini, Resend) — as mesmas
variáveis que você já usa no Windows, mas com `ENV=prod` quando for pra valer:

```bash
nano .env
```

Agora o `.env` **da infra**:

```bash
cd airflow
cp .env.example .env

# uid do seu usuário (sem isso, os logs nascem como root)
echo "AIRFLOW_UID=$(id -u)"

# chave de criptografia das Connections
docker run --rm apache/airflow:3.3.2 python -c \
  "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# segredo de assinatura dos tokens das tasks
openssl rand -hex 32

nano .env    # cole os três + defina AIRFLOW_ADMIN_PASSWORD e POSTGRES_PASSWORD
```

### 4.3 Build e subida

```bash
cd /opt/019jobs/airflow

# ~5-10 min: baixa a imagem do Airflow, instala deps e o Chromium
docker compose build

# roda migrations, cria o admin e o pool "scrapers"
docker compose up airflow-init

# sobe os serviços
docker compose up -d

docker compose ps          # tudo deve ficar "healthy"
docker stats --no-stream   # confira o consumo real
```

### 4.4 Acessar a UI

A porta 8080 está publicada **só em 127.0.0.1** de propósito — VPS é rede
pública e a UI do Airflow não deve ficar exposta. Acesse por túnel SSH, da sua
máquina:

```bash
ssh -L 8080:localhost:8080 usuario@sua-vps
```

Abra `http://localhost:8080` e entre com `AIRFLOW_ADMIN_USER` /
`AIRFLOW_ADMIN_PASSWORD`.

> Se depois quiser acesso por domínio, ponha um Nginx com TLS na frente —
> nunca troque o bind pra `0.0.0.0:8080`.

### 4.5 Primeira execução

A DAG nasce **pausada** (`DAGS_ARE_PAUSED_AT_CREATION=true`). Antes de ligar o
agendamento, teste na mão:

1. Abra a DAG `019jobs_diario`.
2. Clique em **Trigger DAG** (ainda pausada, dá pra disparar manualmente).
3. Vá na aba **Graph** e acompanhe. Clique numa task → **Logs**.

Deu certo? Ative o toggle no canto superior esquerdo. A partir daí roda todo dia
às 06:00 (horário de São Paulo).

> **Dica:** teste com `ENV=dev` no `.env` da raiz na primeira vez. A newsletter
> vai só pro assinante id=1, e você valida o pipeline sem mandar e-mail pra
> base toda.

---

## 5. O `git push` da página estática

`gerar_pagina()` faz `git add/commit/push` do `docs/index.html`. Dentro do
container isso precisa de três coisas — duas já estão resolvidas:

- ✅ `git` instalado (no `Dockerfile`)
- ✅ `safe.directory` configurado (o volume tem dono diferente do usuário do container)
- ✅ identidade do commit (`GIT_AUTHOR_NAME`/`EMAIL` no `.env`)
- ⚠️ **credencial de push** — falta você configurar

A forma mais simples é um remote HTTPS com Personal Access Token. Na VPS, com um
PAT de escopo `repo` (ou `contents:write` se for fine-grained):

```bash
cd /opt/019jobs
git remote set-url origin https://<usuario>:<TOKEN>@github.com/<usuario>/<repo>.git
```

O token fica no `.git/config` do servidor, que não é versionado.

Se o push falhar, `gerar_pagina()` já trata a exceção: a página é gerada e o
pipeline continua. Você vê o aviso no log da task `gerar_pagina`.

---

## 6. Comandos do dia a dia

```bash
cd /opt/019jobs/airflow

docker compose ps                              # status
docker compose logs -f airflow-scheduler       # o log que importa
docker stats --no-stream                       # consumo de RAM
docker compose restart airflow-scheduler       # reiniciar um serviço
docker compose down                            # parar (mantém o histórico)
docker compose down -v                         # parar e APAGAR o metadata DB

# CLI do Airflow
docker compose run --rm airflow-cli airflow dags list
docker compose run --rm airflow-cli airflow dags list-import-errors
docker compose run --rm airflow-cli airflow pools list
```

**Atualizar o código do app** (scrapers, funil, templates): só `git pull`. O
repo é volume montado, não precisa rebuildar.

```bash
cd /opt/019jobs && git pull
```

**Rebuild só é necessário** se você mudar `airflow/requirements.txt` ou o
`Dockerfile`:

```bash
cd airflow && docker compose build && docker compose up -d
```

---

## 7. O bug que a migração corrigiu

Vale entender, porque é o melhor exemplo de por que orquestrador ≠ cron.

`finalizar_ciclo_scraping()` move pra `vagas_removidas` toda vaga com
`ultima_atualizacao < hoje` — a lógica é "não apareceu no scraping de hoje, logo
saiu do ar".

No `app.py` essa função roda **sempre**, dentro do `try/except` que engole
falhas de scraper. Então: se o scraper da Bosch quebrar (timeout, mudança de
layout), as vagas da Bosch não são atualizadas → e em seguida são todas
declaradas removidas. Você perde vagas válidas por causa de um erro técnico, e
a newsletter sai sem elas.

Na DAG, `fechar_ciclo` usa a `trigger_rule` padrão (`all_success`): se qualquer
scraper falhar depois dos retries, a limpeza é **pulada** e os dados ficam
intactos. O resto (`processar_funil`, `gerar_pagina`, `enviar_newsletter`) usa
`all_done`, então a newsletter do dia sai normalmente. No dia seguinte, com
todos os scrapers ok, a limpeza acontece.

Uma linha de configuração resolvendo uma perda de dados silenciosa — é isso que
você está comprando com o Airflow.

---

## 8. Problemas comuns

| Sintoma | Causa e solução |
|---|---|
| DAG não aparece na UI | `docker compose run --rm airflow-cli airflow dags list-import-errors` |
| `ModuleNotFoundError: config` | `PYTHONPATH=/opt/019jobs` ou o volume `../:/opt/019jobs` não subiu. Confira `docker compose config` |
| Scraper falha com `Executable doesn't exist` | Chromium não ficou legível pro uid do container. Rebuild: `docker compose build --no-cache` |
| Logs em `logs/` que você não consegue apagar | `AIRFLOW_UID` errado no `.env`. Corrija e `sudo chown -R $(id -u) logs/` |
| Scheduler reiniciando sozinho | Bateu no `mem_limit` de 1200m. Veja `docker compose logs airflow-scheduler`; se for OOM, garanta que o pool `scrapers` está em 1 slot |
| `Fernet key must be 32 bytes` | `FERNET_KEY` vazio ou inválido no `airflow/.env` |
| Tudo "healthy" mas a DAG não dispara | Ela está pausada. Ligue o toggle |
| Rodou 200 vezes ao ligar | `catchup` — aqui já está `False`, mas é o clássico do Airflow |

---

## 9. Próximos passos de aprendizado

Em ordem de custo/benefício:

1. **Connections e Variables** (`Admin > Connections` / `Variables`). Hoje os
   segredos vêm do `.env` da raiz, porque é o que o `config/settings.py` já lê.
   O jeito Airflow é guardá-los no metadata DB (criptografados com a
   `FERNET_KEY`), com auditoria e sem arquivo no disco.
2. **Alertas de falha.** `on_failure_callback` na DAG, mandando pro seu e-mail
   ou Telegram. Você já tem o Resend configurado — dá pra reaproveitar.
3. **Sensors.** Task que *espera* uma condição em vez de checar num loop.
4. **Datasets / Assets.** Em vez de agendar por horário, disparar a newsletter
   *porque* `vagas_filtradas` foi atualizado. É o modelo moderno do Airflow 3.
5. **DockerOperator.** Rodar cada scraper num container efêmero — isola o
   Chromium e libera a RAM ao terminar. O passo natural se quiser paralelizar
   de verdade nos 4GB.
6. **CeleryExecutor.** Só faz sentido com múltiplas máquinas. Na sua VPS seria
   só peso; entenda o conceito mas não instale.

---

## 10. E o `app.py`?

Continua funcionando. A DAG **importa** `src/` e `config/`, não os substitui, e
não alterei nenhum arquivo do projeto. Você segue rodando `python app.py` no
Windows pra testar, e os testes unitários em `src/test/unit_test/` também.

Quando confiar na DAG, o `app.py` vira só a versão "roda tudo na mão".

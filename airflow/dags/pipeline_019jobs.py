"""
### 019 Jobs - pipeline diario

Substitui o `main()` do `app.py` por tarefas independentes, cada uma com retry,
log e historico proprios.

```
preparar_ciclo
      |
      v
raspar (x80, 1 por vez via pool "scrapers")
      |
      +--> alertar_vazios      (all_done: avisa mesmo se alguem falhou)
      |
      +--> fechar_ciclo        (all_done: limpa SO as empresas que retornaram vagas)
                |
                v
           processar_funil     (all_done)
                |
                v
           gerar_pagina
                |
                v
           enviar_newsletter
                |
                v
           resumo_final        (all_done)
```

**Como `fechar_ciclo` protege os dados?** `finalizar_ciclo_scraping()` move
para `vagas_removidas` as vagas com `ultima_atualizacao < hoje`, mas **so das
empresas cujo scraper retornou >= 1 vaga neste ciclo** (campo `empresas` do
resumo de cada task). Se o scraper da Bosch quebrar - por excecao (task falha)
ou porque voltou `[]` (layout mudou) - as vagas da Bosch ficam intactas, e as
das outras empresas sao limpas normalmente. Por isso `all_done`: uma empresa
quebrada nao trava a limpeza de todas as outras.

(Antes era `all_success`, que nao protegia o caso mais comum: os scrapers
capturam o erro e retornam `[]`, a task "passa" e a limpeza apagava tudo -
foram 403 vagas no run de 2026-12-08.)
"""
from __future__ import annotations

import importlib
import logging
import os
from contextlib import contextmanager
from datetime import timedelta

import pendulum
from airflow.sdk import dag, task

# O codigo do app e montado em /opt/019jobs e entra no PYTHONPATH pelo compose.
from config.settings import SCRAPERS_ATIVOS, SCRAPERS_SEM_ALERTA, EMPRESA_URLS, EMPRESA_NO_BANCO

log = logging.getLogger(__name__)

PROJETO_DIR = "/opt/019jobs"

# So o CI&T nao segue o padrao "chave -> nome do arquivo".
_MODULOS_IRREGULARES = {"CI&T": "Ciandt"}


def _nome_modulo(chave: str) -> str:
    """'CPFL' -> 'Cpfl', 'JohnDeere' -> 'Johndeere', 'CI&T' -> 'Ciandt'."""
    if chave in _MODULOS_IRREGULARES:
        return _MODULOS_IRREGULARES[chave]
    return chave.replace("&", "").replace(" ", "").capitalize()


def _url_empresa(chave: str) -> str:
    """Mesmo fallback case-insensitive do app.py, para o e-mail de alerta."""
    if chave in EMPRESA_URLS:
        return EMPRESA_URLS[chave]
    normalizado = chave.lower().replace("&", "").replace(" ", "")
    for k, url in EMPRESA_URLS.items():
        if k.lower() == normalizado:
            return url
    return ""


# Lista montada no parse da DAG: leve de proposito (so le settings.py, nao
# importa nenhum scraper). E ela que o .expand() usa para criar uma task por scraper.
EMPRESAS = [
    {
        "chave": chave,
        "nome": nome,
        "modulo": _nome_modulo(chave),
        "url": _url_empresa(chave),
        "alertar": chave not in SCRAPERS_SEM_ALERTA,
        # Valor do campo `empresa` nas vagas (para limpar quando o site responde sem vaga na região/tech)
        "empresa_no_banco": EMPRESA_NO_BANCO.get(chave, nome),
    }
    for chave, nome in SCRAPERS_ATIVOS
]


@contextmanager
def _no_diretorio_do_projeto():
    """
    gerar_pagina() usa caminhos relativos ('docs/index.html') e chama `git`
    sem cwd. O processo da task roda em /opt/airflow, entao precisamos entrar
    no repo - e voltar depois, porque o processo pode ser reaproveitado.
    """
    anterior = os.getcwd()
    os.chdir(PROJETO_DIR)
    try:
        yield
    finally:
        os.chdir(anterior)


@dag(
    dag_id="019jobs_diario",
    description="Scraping de vagas, funil tech e newsletter do 019 Jobs",
    # Todo dia as 06:00 no fuso de Sao Paulo.
    schedule="0 6 * * *",
    start_date=pendulum.datetime(2026, 9, 1, tz="America/Sao_Paulo"),
    # catchup=False: ao ligar a DAG, NAO executa retroativamente todos os dias
    # desde start_date. Esquecer isso e o classico "por que rodou 200 vezes?".
    catchup=False,
    # Nunca duas execucoes ao mesmo tempo (evita dois ciclos de scraping
    # concorrendo no Supabase).
    max_active_runs=1,
    default_args={
        "retries": 1,
        "retry_delay": timedelta(minutes=2),
        # Nenhuma task pode ficar mais de 20min pendurada.
        "execution_timeout": timedelta(minutes=20),
    },
    tags=["019jobs", "scraping", "newsletter"],
    doc_md=__doc__,
)
def pipeline_019jobs():

    @task
    def preparar_ciclo() -> None:
        """Valida as tabelas no Supabase e marca o inicio do ciclo."""
        from src.database import database

        database.inicializar_banco()
        database.iniciar_ciclo_scraping()

    @task(
        # pool com 1 slot -> so 1 Chromium por vez, independente do parallelism.
        # E o que mantem o consumo de RAM previsivel na VPS.
        pool="scrapers",
        retries=2,
        retry_delay=timedelta(minutes=3),
        execution_timeout=timedelta(minutes=8),
        # Mostra "Bosch" na UI em vez de "0", "1", "2"...
        map_index_template="{{ nome_empresa }}",
    )
    def raspar(empresa: dict) -> dict:
        """
        Roda UM scraper e salva as vagas. Uma task por empresa, entao a Bosch
        falhar nao impede a Dell de rodar - diferente do loop do app.py.

        O import do modulo e feito aqui dentro (nao no topo do arquivo) para o
        parse da DAG nao carregar os 80 scrapers e o Playwright a cada 5min.
        """
        from airflow.sdk import get_current_context

        from src.database import database
        from src.scrapers import _ats

        # Em TaskFlow o nome do map index vem de uma variavel injetada no
        # contexto (nao de task.op_kwargs, que e a sintaxe dos operators).
        get_current_context()["nome_empresa"] = empresa["nome"]

        modulo = importlib.import_module(f"src.scrapers.{empresa['modulo']}")
        _ats.zerar_brutas()
        vagas = modulo.raspar() or []
        # Vagas que o site devolveu ANTES dos filtros de região/tech. None = o scraper não informa,
        # ou alguma busca falhou no meio (aí o 0 não é confiável).
        brutas = None if _ats.houve_falha() else _ats.vagas_brutas()
        empresas = {v.get("empresa") for v in vagas if v.get("empresa")}
        if not vagas and brutas:
            # Site OK, só nada na região/tech: sem alerta, e as vagas antigas da empresa podem ser limpas.
            log.info("%s: %d vagas no site, nenhuma na regiao/tech", empresa["nome"], brutas)
            empresas.add(empresa["empresa_no_banco"])

        novas = sum(1 for vaga in vagas if database.salvar_vaga(vaga))
        log.info("%s: %d vagas coletadas, %d novas", empresa["nome"], len(vagas), novas)

        # Retorno pequeno de proposito: XCom e uma coluna no Postgres do
        # Airflow, nao um datastore. As vagas ja foram para o Supabase.
        return {
            "nome": empresa["nome"],
            "url": empresa["url"],
            "alertar": empresa["alertar"],
            "coletadas": len(vagas),
            "brutas": brutas,
            "novas": novas,
            # Valor do campo `empresa` gravado nas vagas (pode diferir do nome
            # exibido, ex.: "Ambev Tech", "3M"). E o que o fechar_ciclo usa.
            "empresas": sorted(empresas),
        }

    @task(trigger_rule="all_done")
    def alertar_vazios(resumos: list[dict]) -> None:
        """
        Avisa por e-mail sobre scrapers cujo SITE voltou 0 vagas (layout mudou /
        scraper quebrado). Havia vagas mas nenhuma na regiao/tech -> nao alerta. `all_done` porque o alerta e justamente o que
        interessa quando algo deu errado acima.
        """
        vazios = [(r["nome"], r["url"]) for r in resumos
                  if r and r["coletadas"] == 0 and not r.get("brutas") and r.get("alertar", True)]
        if not vazios:
            log.info("Todos os scrapers retornaram vagas.")
            return

        log.warning("%d scraper(s) sem vagas: %s", len(vazios), [v[0] for v in vazios])
        from src.newsletter.enviar_alerta import enviar_alerta_scrapers_vazios

        enviar_alerta_scrapers_vazios(vazios)

    @task(trigger_rule="all_done")  # seguro: a limpeza e por empresa (ver doc_md)
    def fechar_ciclo(resumos: list[dict]) -> None:
        """Move para `vagas_removidas` as vagas que nao apareceram hoje (so empresas que funcionaram)."""
        from src.database import database

        ok = [r for r in resumos if r]  # task que falhou nao gera resumo
        empresas_ok = {e for r in ok for e in r.get("empresas", [])}
        log.info("Ciclo com %d/%d scrapers retornando vagas. Limpando: %s",
                 sum(1 for r in ok if r["coletadas"]), len(EMPRESAS), sorted(empresas_ok))
        database.finalizar_ciclo_scraping(empresas_ok)

    @task(trigger_rule="all_done")
    def processar_funil() -> None:
        """Classifica tech/non-tech (palavras-chave + Gemini nas duvidas)."""
        from src.database.processa_funil import processar_funil as executar

        executar()

    @task(trigger_rule="all_done")
    def gerar_pagina() -> None:
        """Gera docs/index.html e publica no GitHub Pages."""
        from src.gerar_pagina import gerar_pagina as executar

        with _no_diretorio_do_projeto():
            executar()

    @task
    def enviar_newsletter() -> None:
        """Envia a newsletter. ENV=dev manda so para o assinante id=1."""
        from config.settings import ENV
        from src.newsletter.enviar_newsletter import enviar_emails

        modo_dev = ENV == "dev"
        log.info("Enviando newsletter (dev=%s)", modo_dev)
        enviar_emails(dev=modo_dev)

    @task(trigger_rule="all_done")
    def resumo_final(resumos: list[dict]) -> None:
        """Log consolidado da execucao. `all_done` para sempre reportar."""
        from src.database import database

        ok = [r for r in resumos if r]
        log.info(
            "RESUMO | scrapers ok: %d/%d | novas vagas: %d | ativas: %d | removidas: %d",
            len(ok),
            len(EMPRESAS),
            sum(r["novas"] for r in ok),
            database.contar_vagas(),
            database.contar_vagas_removidas(),
        )

    # ---------------------------------------------------------------------
    # Montagem do grafo. Passar o retorno de uma task como argumento de outra
    # ja cria a dependencia - nao precisa declarar com >> alem do necessario.
    # ---------------------------------------------------------------------
    inicio = preparar_ciclo()

    # .expand() = dynamic task mapping: uma task por item da lista, criadas
    # pelo scheduler. E o substituto do `for` do app.py.
    resumos = raspar.expand(empresa=EMPRESAS)
    inicio >> resumos

    alerta = alertar_vazios(resumos)
    limpeza = fechar_ciclo(resumos)

    funil = processar_funil()
    pagina = gerar_pagina()
    newsletter = enviar_newsletter()
    final = resumo_final(resumos)

    limpeza >> funil >> pagina >> newsletter >> final
    alerta >> final


pipeline_019jobs()

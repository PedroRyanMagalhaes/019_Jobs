# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project does

**019 Jobs** is a daily job-scraping pipeline targeting tech companies in the Campinas/São Paulo region of Brazil. It:
1. Scrapes job listings from ~25 companies using Playwright
2. Saves results to Supabase
3. Classifies jobs as tech/non-tech via keyword matching and Gemini AI fallback
4. Sends a daily newsletter via Resend to subscribers

## Running the project

```bash
# Activate virtual environment (Windows)
.venv\Scripts\activate

# Run the full pipeline (scrape → filter → newsletter)
python app.py

# Run a single scraper test (headless=False, isolated SQLite DB)
python src/test/unit_test/test_bosch.py

# Run only the smart funnel (classification step)
python src/database/processa_funil.py

# Send newsletter manually
python src/newsletter/enviar_newsletter.py --dev   # dev mode: sends only to subscriber id=1
python src/newsletter/enviar_newsletter.py         # production: sends to all subscribers

# Manage subscribers
python src/newsletter/gerenciar_assinantes.py
```

## Required `.env` variables

```
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=
GEMINI_API_KEY=
RESEND_API_KEY=
EMAIL_FROM=noreply@zerodezenovejobs.com.br
ENV=dev   # "dev" sends newsletter only to subscriber id=1; "prod" sends to all
```

## Architecture

### Data flow
`app.py` orchestrates: scrapers → `database.salvar_vaga()` → `processar_funil()` → `enviar_emails()`

### Supabase tables
- `vagas` — active job listings (deduplicated by `url_vaga`); `classificacao_ia` stores the funnel result for every job
  (`tech funil` / `tech IA` / `non-tech funil` / `non-tech IA`; NULL = not classified yet)
- `vagas_filtradas` — jobs that passed the tech funnel
- `vagas_removidas` — jobs no longer found on company sites
- `assinantes` — newsletter subscribers with `token_cancelamento` for unsubscribe links

At the end of each run, `finalizar_ciclo_scraping(empresas_ok)` moves `vagas` rows whose `ultima_atualizacao` is before today into `vagas_removidas` (only for companies whose scraper returned jobs) and deletes them from `vagas` and `vagas_filtradas`.

### Scraper contract
Every module in `src/scrapers/` must export a single function:
```python
def raspar() -> list[dict]:
    # returns list of dicts with keys: empresa, titulo, localizacao, modelo_trabalho, url_vaga
```

Scrapers read the ATS's own JSON API (or server-rendered HTML) with `requests` — **no Playwright**, except `Huawei.py`.
Shared helpers live in `src/scrapers/_ats.py`: `raspar_gupy` (`__NEXT_DATA__`), `raspar_workday` (API `/wday/cxs/...`, facets resolved by name),
`smartrecruiters_vagas`, `greenhouse_vagas`, `successfactors_csb_vagas` (⚠️ results depend on `locale`), `phenom_vagas`,
`radancy_vagas` / `radancy_facet_vagas`, `izirh_vagas`, `vagascom_vagas`, `avature_feed` / `avature_detalhe` / `avature_modelo`,
`eightfold_vagas`, `successfactors_rmk_vagas` (classic SF, HTML), `recruitee_vagas`, `inhire_vagas`, `get_html`,
`modelo_trabalho`, `slugify`, and the filters `eh_rmc` (Campinas metro cities) / `eh_tech` (tech terms in title/area).
Scrapers added on 2026-12-09 (`data/levantamento-novas-empresas.md`) use `eh_regiao` instead: RMC + Jundiaí, Sorocaba and
Piracicaba (Atibaia deliberately excluded), accept remote-Brazil jobs, and skip talent pools (`eh_banco_talentos`);
Gupy ones just call `regra_gupy(empresa_tech=...)`.
Big non-tech companies (banks, pharma, consumer goods, logistics) must pass `eh_rmc` **and** `eh_tech` so the Gemini funnel
isn't flooded; tech companies take every RMC job (plus remote-Brazil where noted).
Rules for new scrapers: filter country/region **at the source** (never download worldwide jobs; prefer country-level over
city/radius searches so the raw count tells "site OK" apart from "nothing in the region"), call `somar_brutas` if not using a helper, keep the `url_vaga` format stable
(it is the dedup key), and prefer the API to Playwright. Per-site notes: `data/mapeamento-sites-vagas.md`.

`finalizar_ciclo_scraping(empresas_ok)` only removes stale jobs of companies whose scraper worked this cycle. "Worked" =
returned ≥1 job, **or** the site returned jobs but none passed the region/tech filter. The "scrapers vazios" alert e-mail
fires only when the **site itself** returned 0 jobs (broken scraper), not when filters dropped everything. This uses the raw
counter in `_ats.py` (`zerar_brutas` / `vagas_brutas` / `houve_falha`). Every list-fetching helper is decorated with
`@_conta_brutas`; scrapers with their own fetch code call `somar_brutas(len(raw_list))`; any helper or `get_html` exception
sets `houve_falha()` so a partial fetch never counts as "site OK". A scraper that reports nothing (`None`) keeps the old
behaviour (0 → alert, jobs preserved). `EMPRESA_NO_BANCO` maps keys whose `empresa` field differs from the display name.
`SCRAPERS_SEM_ALERTA` is empty on purpose.

### Smart funnel (`src/filtro_funil.py` + `src/database/processa_funil.py`)
Three-stage classification:
1. **NON_TECH_KEYWORDS match** → classified as `non-tech`, skipped
2. **TECH_KEYWORDS match** → classified as `tech funil`, saved to `vagas_filtradas`
3. **No match (dúvida)** → sent to Gemini API in batches of 20 (retries on 503/429) → `tech IA` or `non-tech IA`

The funnel reads every `vagas` row with `classificacao_ia IS NULL` (any date) and writes the result back, so each job —
tech or non-tech — is classified exactly once and never re-sent to Gemini. If Gemini fails, the batch stays NULL and is
retried next cycle.

### Newsletter
Templates are Jinja2 HTML files in `src/templates/`. The newsletter renders today's new tech jobs and the full active job count, with a per-subscriber unsubscribe token embedded in each email.

## Adding a new scraper

1. Create `src/scrapers/NewCompany.py` implementing `raspar()`
2. Add the URL to `EMPRESA_URLS` in `config/settings.py`
3. Add an entry to `SCRAPERS_ATIVOS` in `config/settings.py` (key = module file name, capitalized — the Airflow DAG derives the module from it)
4. Import the module and add it to `SCRAPERS_MAP` in `app.py`
5. Copy `src/test/unit_test/TEMPLATE_TEST.py` → `test_newcompy.py` and adapt it

## Testing scrapers

Unit tests in `src/test/unit_test/` use an isolated SQLite DB (not Supabase) so they don't pollute production data. Each test sets `headless=False` for visual debugging. Run them directly as scripts, not via pytest.

```bash
python src/test/unit_test/test_generalmotors.py
```

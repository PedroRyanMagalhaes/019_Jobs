# Mapeamento de sites de vagas — empresas sem scraper

> Levantamento feito no Chrome em 2026-12-08, a partir de `data/Verificação de Empresas em Campinas e Região.pdf`.
> Objetivo: documentar cada site (ATS, URLs, API, filtros, botões/seletores) para depois codar os scrapers.
> Região-alvo (RMC): Campinas, Hortolândia, Sumaré, Paulínia, Valinhos, Vinhedo, Indaiatuba, Jaguariúna, Americana,
> Holambra, Monte Mor, Itatiba, Nova Odessa, Santa Bárbara d'Oeste, Cosmópolis, Artur Nogueira, Pedreira, Morungaba,
> Santo Antônio de Posse, Engenheiro Coelho.

## Como ler

- **ATS**: sistema de recrutamento por trás da página (decide a estratégia do scraper).
- **Estratégia recomendada**: preferir API JSON (sem Playwright) quando existir — mais rápido, mais leve na VPS.
- **Vagas RMC**: quantidade encontrada na região no dia do levantamento (0 = documentado mesmo assim).

---

## Regras gerais para os scrapers novos (decididas em 2026-12-08)

1. **Filtrar na fonte, nunca depois.** Empresa internacional → a requisição já vai com filtro de país Brasil
   (facet `Location_Country` no Workday, `country=br` no SmartRecruiters, `location=` no Lever, etc.).
   Nada de baixar centenas de vagas do mundo para descartar no Python.
2. **Depois do país, filtrar RMC** (cidades da lista acima) + **remoto Brasil** quando a empresa for tech.
3. **Filtrar área de TI na fonte quando o ATS deixar** (Workday `jobFamilyGroup`, SmartRecruiters `department`,
   Lever `team`), para não lotar o funil/Gemini com vaga não-tech.
4. Preferir API JSON a Playwright (mais rápido, menos RAM na VPS, menos timeout).

---

## Receitas por ATS (reutilizáveis)

### Gupy (`<empresa>.gupy.io`)
- Página SSR (Next.js). Todas as vagas vêm em `<script id="__NEXT_DATA__">` → `props.pageProps.jobs[]`.
- Campos por vaga: `id`, `title`, `type`, `department`, `workplace.address.city`, `workplace.workplaceType` (`on-site` | `hybrid` | `remote`).
- URL da vaga: `https://<empresa>.gupy.io/jobs/<id>`.
- Basta `requests.get` + `json.loads` do `__NEXT_DATA__` — **não precisa Playwright**.
- Já usado no projeto: Ype, Kryptus, Ambevtech, Eldorado, Honda (conferir se usam Playwright e migrar).

### Gupy — portal agregador (`portal.gupy.io`) ⭐ descoberta
- URL de busca: `https://portal.gupy.io/job-search/term=<termo>&city=Campinas`
- SSR: `__NEXT_DATA__` → `props.pageProps.initialJobList` = `{ data: [...], pagination: {limit, offset, total} }`.
- Campos: `id`, `name`, `careerPageName` (empresa), `careerPageUrl`, `city`, `state`, `workplaceType`, `type`, `publishedDate`, `applicationDeadline`, `jobUrl`, `description`.
- Mostra 12 por página; paginação ainda não testada (ver `params`/`searchFilters` no pageProps; provável query `&page=N`).
- Só referência técnica (a lista de empresas é definida pelo Pedro, não por descoberta automática).

### SmartRecruiters
- API pública, sem auth, com CORS liberado:
  `GET https://api.smartrecruiters.com/v1/companies/<CompanyId>/postings?country=br&city=<Cidade>&limit=100&offset=0`
- Resposta: `totalFound`, `content[]` com `name`, `location.city`, `location.remote`, `ref` (URL da API da vaga), `id`.
- URL pública da vaga: `https://jobs.smartrecruiters.com/<CompanyId>/<id>`.
- Já usado: Bosch (hoje via Playwright e deu **timeout** no run de 2026-12-08 → migrar Bosch para a API).

### Workday (`<tenant>.wdN.myworkdayjobs.com/<site>`)
- API JSON: `POST https://<tenant>.wdN.myworkdayjobs.com/wday/cxs/<tenant>/<site>/jobs`
  body: `{"appliedFacets":{},"limit":20,"offset":0,"searchText":"<texto>"}`
- Resposta: `total`, `jobPostings[]` com `title`, `locationsText`, `externalPath`, `postedOn`.
- Filtro de local: usar `appliedFacets` (`locations`/`Location_Country`) — IDs aparecem na URL da página quando se filtra manualmente.
- Já usado: Samsung, Motorola, Toyota, Goodyear, Tresm (3M).

---

### Lever (`jobs.lever.co/<empresa>`)
- API pública JSON, sem auth: `GET https://api.lever.co/v0/postings/<empresa>?mode=json`
  (aceita filtros `&location=Campinas,%20SP`, `&team=`, `&commitment=`, `&skip=&limit=`).
- Campos: `id`, `text` (título), `categories.location`, `categories.allLocations[]`, `categories.team`, `categories.department`,
  `categories.commitment`, `workplaceType` (`onsite` | `hybrid` | `remote`), `country`, `createdAt` (epoch ms), `hostedUrl`, `applyUrl`, `descriptionPlain`.
- HTML (se precisar): cada vaga é `.posting`; título `.posting-title h5`; local `.posting-categories .location`;
  tipo `.workplaceTypes`; link `a.posting-title[href]`. Filtros no topo: LOCATION TYPE / LOCATION / TEAM / WORK TYPE.

---

## Scrapers existentes que QUEBRARAM (run local 2026-12-08)

Run local `ENV=dev python app.py`: 151 novas, 198 ativas, 14 scrapers sem vagas, newsletter dev OK.
Diagnóstico no Chrome de cada um:

> ✅ **CORRIGIDOS em 2026-12-08** (API JSON, sem Playwright; helpers em `src/scrapers/_ats.py`):
> Kryptus 9 · Ype 2 · Honda 14 · Ambevtech 2 · Eldorado 31 · Samsung 10 · Motorola 3 · Toyota 104 · 3M 10 · CI&T 67 · Kumulus 1 · Dell 0 (real; API OK).
> Huawei: portal "la" retorna 0 vagas para **qualquer** país (API `getJob/newHr/page/...` com totalRows=0) → sem vagas publicadas, nada a corrigir.

| Scraper | Resultado no run | Site tem vaga? | Causa | Correção |
|---|---|---|---|---|
| **Kryptus** (Gupy) | 0 | **SIM** — 11 vagas (Campinas + remoto) | Gupy trocou classes CSS: scraper usa `div.sc-d1f2599d-2/-3`, agora é `eco-…`/`e18gn50n…` | Ler `__NEXT_DATA__` (receita Gupy) |
| **Ype** (Gupy) | 0 | **SIM** — 90 vagas (Amparo, Salto, Extrema… checar RMC) | idem | idem |
| **Honda** (Gupy) | 0 | **SIM** — 31 vagas, várias em **Sumaré** | idem | idem |
| **Ambevtech** (Gupy) | 1 | SIM — 3 total, **2 na RMC** (Jaguariúna, Campinas) | timeout no filtro de estado + mesmo problema de seletor | idem |
| **Eldorado** (Gupy) | conferir | provavelmente sim | mesmo código Gupy — conferir | idem |
| **Samsung** (Workday) | 0 (timeout) | **SIM** — 14 no Brasil, várias tech em **Campinas** (Eng. Software, ML, P&D) | `page.goto(..., wait_until="networkidle")` nunca conclui no Workday | API Workday (receita) — `appliedFacets.Location_Country=[1a29bb…]` |
| **Motorola** (Workday) | 0 (timeout) | SIM — 5 (3 "Brazil Remote Work", tech) | idem | API Workday, tenant `motorolasolutions`, site `Careers` |
| **Toyota** (Workday) | 0 (timeout) | SIM — 104 com os 2 `locations` atuais (maioria **Sorocaba**) | idem; e conferir se os ids de location são mesmo Indaiatuba/Sorocaba | API Workday, tenant `toyota`, site `TLAC` |
| **3M / Tresm** (Workday) | 0 (timeout) | SIM — 10 no Brasil (Sumaré, tech) | idem | API Workday, tenant `3m`, site `Search` |
| **Dell** | 0 (timeout) | site **mudou** — hoje 0 em Hortolândia (2 no Brasil, Eldorado do Sul/RS) | jobs.dell.com (Radancy) agora redireciona p/ **Oracle Recruiting Cloud** | ver seção Dell abaixo |
| **CI&T** | 0 | **SIM** — mudou p/ Lever | site antigo desativado | ver seção CI&T abaixo |
| **Kumulus** (Quickin) | 0 | **SIM** — 3 vagas (1 Campinas remoto, 2 SP) | Quickin refez o front (Nuxt), não existe mais `<table>` | API pública Quickin (abaixo) |
| **General Motors** | 0 | 18 no Brasil, **nenhuma na RMC** (São Caetano, Gravataí/Passagem, Joinville) | scraper OK — 0 é real | nada |
| **CNH Industrial** | 0 | 3 no Brasil (Curitiba, Sorocaba, Piracicaba) — **0 na RMC** | scraper OK — 0 é real | nada |
| Enforce | 0 novas | 3 válidas (já existiam) | OK | nada |

### ⚠️ Bug de design: scraper quebrado apaga vagas
`finalizar_ciclo_scraping()` move para `vagas_removidas` toda vaga com `ultima_atualizacao < hoje`.
Quando um scraper **falha** (timeout/seletor), as vagas daquela empresa somem como se tivessem fechado —
nesse run foram **403 vagas movidas**. Sugestão: só remover vagas de empresas cujo scraper rodou com sucesso
(retornou ≥1 vaga ou terminou sem exceção), e pular as empresas em `scrapers_vazios`.

### Dell — Oracle Recruiting Cloud (novo)
- Site: https://enterpriseplatform.dell.com/hcmUI/CandidateExperience/en/sites/careers (siteNumber **`CX_1001`**)
- UI: campo "Job title, skill, keyword, event" + "Near Location" (autocomplete: escolher "HORTOLANDIA, SP, Brazil") + botão lupa; raio padrão 25 mi.
- **API JSON pública** (GET, sem token):
  `https://enterpriseplatform.dell.com/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true&expand=requisitionList&finder=findReqs;siteNumber=CX_1001,limit=100,locationId=<id>`
  - Hortolândia: `locationId=100000166503675,radius=25,radiusUnit=MI` → 0 hoje
  - Brasil (país): `locationId=300000000464831` → 2 hoje
  - Ids de local: `GET /hcmRestApi/resources/latest/recruitingCESearchAutoSuggestions?expand=all&onlyData=true&finder=findByLoc;string=<texto>&limit=20`
  - Campos: `items[0].TotalJobsCount`, `items[0].requisitionList[]` → `Title`, `PrimaryLocation`, `WorkplaceType`, `Id`, `PostedDate`.
  - URL da vaga: `https://enterpriseplatform.dell.com/hcmUI/CandidateExperience/en/sites/careers/job/<Id>`
- Recomendo: buscar Brasil (`300000000464831`) e filtrar RMC/remoto no Python (volume é minúsculo).

### Kumulus — Quickin (novo)
- API pública: `GET https://api.quickin.io/public/careersites/kumulus/jobs?sort=-created_at&limit=50&page=1`
  → `{docs[], total, pages}`; campos `_id`, `title`, `city`, `region`, `country`, `workplace_type` (remote/hybrid/on-site), `position_category`, `created_at`.
- URL da vaga: `https://jobs.quickin.io/kumulus/jobs/<_id>`

### CI&T — mudou para Lever ⚠️ CORRIGIR
- Antes: `https://ciandt.com/br/pt-br/carreiras/oportunidades` (Playwright) → retornou **0 vagas** no run.
- Agora: https://jobs.lever.co/ciandt → **93 vagas** no total.
  - `Campinas, SP`: 6 (5 hybrid, 1 onsite) · `Brazil` remote: 59 · `Brazil` hybrid/onsite: 2 · `São Paulo, SP`: 2 · resto exterior.
- **Estratégia**: `requests.get("https://api.lever.co/v0/postings/ciandt?mode=json")` e filtrar
  `categories.location in ("Campinas, SP", "Brazil")` (CI&T é sede em Campinas; remotas Brasil fazem sentido para a newsletter — decidir).
- Mapeamento para o contrato `raspar()`:
  - `titulo` = `text` (vem com prefixo tipo `[Job - 32084]` → limpar com regex `^\[Job - \d+\]\s*`)
  - `localizacao` = `categories.location`
  - `modelo_trabalho` = `workplaceType` (onsite→Presencial, hybrid→Híbrido, remote→Remoto)
  - `url_vaga` = `hostedUrl`
- Sem Playwright, sem cookies (`data/ciandt_cookies.json` deixa de ser necessário).
- Todas as vagas são tech → ótimo para o funil (não sobrecarrega o Gemini).

---

## Empresas do PDF — scrapers criados em 2026-12-08 ✅

Todos via `requests` (sem Playwright), helpers em `src/scrapers/_ats.py`. Resultado do 1º teste:

| Scraper | Fonte | Regra | Vagas |
|---|---|---|---|
| Cadence | Workday, facet `CAMPINAS 01` | tudo (100% engenharia) | 1 |
| HP | Workday, Brazil | RMC ou remoto | 0 |
| Broadcom | Workday, `Brazil-Remote Location` | tudo (remoto) | 1 |
| Santander | Workday, Brazil + 9 `jobFamilyGroup` de TI | RMC | 1 |
| Bayer | Workday, Brazil + `Information Technology` | RMC | 0 |
| Serasa | SmartRecruiters `Experian`, br | RMC+tech, ou remoto de área tech | 12 |
| Syngenta | SmartRecruiters `SyngentaGroup`, br | RMC + tech | 0 |
| DHL | Phenom `/widgets` (keywords=Campinas) | RMC + (category IT ou tech) | 4 |
| Merck | Phenom `/widgets` | RMC + tech | 0 |
| BASF | SuccessFactors CSB `red_SA`, Brasil | RMC + tech, sem banco de talentos | 0 |
| Nestlé | SuccessFactors clássico, busca por cidade | RMC + tech | 0 |
| Unilever | Radancy (Campinas/Valinhos/Indaiatuba/Vinhedo, 2 págs) | RMC + tech | 0 |
| Synopsys | Radancy "Brazil" (2 págs) | RMC ou remoto BR | 0 |
| PepsiCo | Jibe `/api/jobs?location=Brazil` | RMC + tech | 0 |
| Assertiva, ClearSale, Icaro | Gupy | RMC + remoto (sem banco de talentos) | 2 / 0 / 0 |
| Itaú, Eurofarma, Suzano | Gupy | RMC + tech | 0 |

Não codados: Movile e Sofist (Gupy agora dá 404), Aché, Mercedes-Benz, FedEx e os PENDENTES abaixo (sem mapeamento).
Os que costumam dar 0 estão em `SCRAPERS_SEM_ALERTA` (não disparam o e-mail de vazios).

## Empresas do PDF — notas de mapeamento

<!-- status: ✅ mapeado | ⚠️ parcial | ❌ sem vagas na RMC / fora -->

### Syngenta ✅ — SmartRecruiters
- Site: https://jobs.syngenta.com/ (front próprio; candidatura vai para SmartRecruiters `SyngentaGroup`)
- Banner de cookies: botões "ACCEPT ALL COOKIES" / "DECLINE COOKIES" (só importa se usar Playwright).
- Filtros na página: Locations, Job Functions, On-site/Remote/Hybrid, Permanent/Internship/Temporary.
- **Estratégia**: API SmartRecruiters, CompanyId = `SyngentaGroup`, iterar cidades da RMC.
  - `?country=br&city=Paulínia` → 12 vagas; `city=Holambra` → 2; `city=Campinas` → 0. Brasil total: 38.
- Perfil: estágio técnico, jovem aprendiz, banco de talentos — **pouca vaga tech**; vagas de TI/Data aparecem em São Paulo.
- Prioridade: média-baixa.

### Itaú Unibanco ❌ — Gupy
- https://vemproitau.gupy.io/ — 83 vagas, **0 na RMC** (São Paulo concentra 74).
- Se quiser cobrir: mesma receita Gupy filtrando `workplace.address.city` ∈ RMC. Prioridade: baixa.

### ClearSale ❌ — Gupy
- https://clearsale.gupy.io/ — página ativa, **0 vagas** em 2026-12-08. Receita Gupy pronta para quando abrir.

### Movile ❌ — Gupy
- https://movile.gupy.io/ — página existe, **0 vagas**. (Movile/iFood: iFood já tem scraper.)

### Sofist ❌ — Gupy
- https://sofist.gupy.io/ — página existe, **0 vagas**.

### Icaro Tech ⚠️ — Gupy
- https://icarotech.gupy.io/ — 1 item, só "Banco de Talentos" (remoto). Filtrar títulos "Banco de Talentos".

### HP Inc. ⚠️ — Workday
- https://hp.wd5.myworkdayjobs.com/ExternalCareerSite
- API: `POST /wday/cxs/hp/ExternalCareerSite/jobs` respondeu 200; `searchText:"Campinas"` → 0.
- TODO: testar facet de país Brasil (não confirmado se HP tem vaga no Brasil hoje).

### BASF ❌ — SAP SuccessFactors (Career Site Builder)
- Site: https://basf.jobs/red_SA/search/ (site "red_SA" = América do Sul). Banner OneTrust → botão **"Reject All"**.
- Página de busca: campo "Search by title, keyword or ID" + botão **"Find jobs"**; facetas à esquerda (Country/Region, State/Province, City, Company, Business area, Field).
- **API interna**: `POST https://basf.jobs/services/recruiting/v1/jobs` com header `X-CSRF-Token: window.CSRFToken`
  (o token vem no HTML da página → precisa GET na página antes, com sessão/cookies).
  body: `{"locale":"pt_BR","pageNumber":0,"sortBy":"","keywords":"","location":"","facetFilters":{},"brand":"","skills":[],"categoryId":0,"alertId":"","rcmCandidateId":""}`
  resposta: `totalJobs`, `jobSearchResult[].response` com `unifiedStandardTitle`, `jobLocationShort[]`, `id`, `urlTitle`, `custWorkFlexibility`.
  URL da vaga: `https://basf.jobs/red_SA/job/<urlTitle>/<id>/`
- 2026-12-08: **9 vagas no Brasil**, todas Banco de Talentos/AGRO comercial; só aparece "Santo Antonio de Posse" (RMC) dentro de banco de talentos PCD. **0 tech na RMC.**
- Prioridade: baixa.

### Bayer ❌ — Workday
- Front: https://jobs.bayer.com/ → ATS `https://bayer.wd103.myworkdayjobs.com/en-US/Bayer_External_Career_Site`
- API: `POST https://bayer.wd103.myworkdayjobs.com/wday/cxs/bayer/Bayer_External_Career_Site/jobs`
- Facetas disponíveis: `country`, `region`, `jobFamilyGroup` (usar para filtrar TI na fonte), `workerSubType`, `remoteType`.
- 2026-12-08: searchText "Brazil" → 6; "Campinas" → 0; "Paulinia" → 0. **0 na RMC.**
- Prioridade: baixa.

### Merck ❌ — Phenom People
- https://careers.merckgroup.com/global/en/search-results?keywords=Campinas → "There are currently no jobs matching your search".
- Phenom: dados da busca ficam em `window.phApp.ddo` (chave `eagerLoadRefineSearch` → `data.jobs[]`, `totalHits`).
  Banner de cookies: botões **"Deny" / "Allow"**.
- 2026-12-08: **0 em Campinas.** Prioridade: baixa.

### Nestlé ❌ — SAP SuccessFactors (clássico, HTML)
- Site BR: https://www.nestle.com.br/carreiras (tem página de área "TI"/GLOBE, mas sem lista própria) → vagas em https://jobdetails.nestle.com/search/
- Busca: `https://jobdetails.nestle.com/search/?q=&locationsearch=<cidade>` — HTML server-side, dá pra usar `requests` + BS4:
  - linhas: `tr.data-row`; título/link: `a.jobTitle-link`; local: `.jobLocation`; total: `.paginationLabel` ("Results 1 – 10 of N").
  - paginação: `&startrow=10,20,...`
- ⚠️ Quando não acha a cidade, **devolve vagas aleatórias do mundo** — filtrar `.jobLocation` por cidade da RMC.
- 2026-12-08: Brasil 98 vagas (maioria São Paulo, comercial/supply). **0 na RMC.** Prioridade: baixa.

### Suzano ⚠️ — Gupy
- https://suzano.gupy.io/ — 64 vagas; RMC: 1 (Estágio Técnico, Americana). Nada tech. Prioridade: baixa.

### Assertiva ⚠️ — Gupy
- https://assertiva.gupy.io/ — 2 vagas, ambas Campinas híbrido (Executivo de Vendas SaaS B2B, Gestão Comercial).
- Empresa é tech (SaaS de dados), mas no momento só vagas comerciais. Receita Gupy. Prioridade: média.

### Eurofarma ❌ — Gupy
- https://eurofarma.gupy.io/ — 51 vagas, **0 na RMC**. Prioridade: baixa.

### Aché ⚠️ — Gupy?
- `ache.gupy.io` existe mas com **0 vagas** — provavelmente usam outro subdomínio/ATS. TODO: achar portal oficial.

### Mercedes-Benz ❌
- `mercedes-benz.gupy.io` → "PAGINA DESATIVADA". Notícias indicam que a fábrica de Campinas passou para a **Sany**. TODO: checar jobs.mercedes-benz.com.

### Subdomínios Gupy testados que NÃO existem ("Not found")
`santander`, `raizen`, `gruponc` (EMS), `nttdata`, `serasaexperian`, `magalu`, `agibank`, `brf` (existe mas 0 vagas) — essas empresas usam outro ATS/subdomínio; mapear pelo site oficial.

### Cadence Design Systems ✅ — Workday ⭐ (tech, tem Campinas)
- https://cadence.wd1.myworkdayjobs.com/External_Careers
- API: `POST https://cadence.wd1.myworkdayjobs.com/wday/cxs/cadence/External_Careers/jobs`
- Facetas: `Location_Country`, `Location_Region_State_Province`, `workerSubType`, `timeType`, `locationMainGroup` (→ `locations`).
- 2026-12-08: Brasil 27–28 vagas (26 Belo Horizonte, **1 "CAMPINAS 01"**: Design Engineer II: Design Verification).
- **Filtro na fonte**: pegar o facet `locationMainGroup > locations` com descriptor `CAMPINAS 01` (ler o `id` do array `facets`
  numa 1ª chamada com `limit:1` — o id não é estável entre tenants) e mandar em `appliedFacets: {"locations": ["<id>"]}`.
  Alternativa: `Location_Country` = Brazil e filtrar `locationsText` contendo "CAMPINAS".
- Todas vagas de engenharia/semicondutores → 100% tech. Prioridade: **alta** (poucas vagas, mas qualificadas).

### HP Inc. ⚠️ — Workday
- https://hp.wd5.myworkdayjobs.com/ExternalCareerSite — 877 vagas no mundo.
- API: `POST /wday/cxs/hp/ExternalCareerSite/jobs`. Facetas: `jobFamilyGroup`, `Location_Country`, `Location_Region_State_Province`, `workerSubType`, `timeType`, `locationMainGroup`.
- **Filtro Brasil na fonte**: `appliedFacets: {"Location_Country": ["1a29bb1357b240ab99a2fa755cc87c0e"]}` (mesmo id de Brasil usado em Samsung/3M — é o id global do Workday para Brazil).
- 2026-12-08: Brasil 13 — Porto Alegre (Software Systems Engineer, ML Dev Intern ×2) e Barueri (estágios, CS). **0 na RMC.**
- Prioridade: baixa (sem RMC hoje). Se quiser remoto/BR tech: filtrar `jobFamilyGroup` de engenharia.

### Broadcom (Symantec) ❌ — Workday
- https://broadcom.wd1.myworkdayjobs.com/External_Career — API `POST /wday/cxs/broadcom/External_Career/jobs`.
- 2026-12-08: searchText "Brazil" → 1 (Solutions Architect, Brazil-Remote); Campinas → 0. Prioridade: baixa.

### Synopsys ❌ — Radancy (TMP) + Avature
- https://careers.synopsys.com/search-jobs/<termo> (HTML server-side, Radancy).
  - Lista: `#search-results-list li`; total: `#search-results[data-total-results]`; o `#search-results` também expõe `data-ajax-url` (endpoint AJAX de paginação).
  - Vaga: `https://careers.synopsys.com/job/<cidade>/<slug>/44408/<id>`.
- 2026-12-08: "Brazil" → 2 (não relevantes); "Campinas" → 0. Prioridade: baixa.

### Serasa Experian ⚠️ — SmartRecruiters
- Front: https://jobs.experian.com/jobs (próprio) → ATS SmartRecruiters, CompanyId **`Experian`**.
- API: `GET https://api.smartrecruiters.com/v1/companies/Experian/postings?country=br&city=<Cidade>&limit=100`
  - Campo `department.label` permite filtrar TI na fonte do lado do Python: `Technology`, `Data Management`, `Product Management`…
- 2026-12-08: Brasil **178**; São Paulo 142; **Campinas 0** (aparecem às vezes "PV | Executivo de Vendas Externas – Campinas", comercial).
- Tem várias vagas tech **remotas** (ex.: "Engenheiro Fullstack Java & Angular Pleno — remote"). Decidir se a newsletter aceita remoto-BR.
- Prioridade: média (só se aceitar remoto).

### Santander ⚠️ — Workday (bom exemplo de filtro de TI na fonte)
- Hub: https://www.santander.com.br/trabalheconosco → ATS https://santander.wd3.myworkdayjobs.com/pt-BR/SantanderCareers
  (a página também linka Gupy de empresas do grupo: `webmotors.gupy.io`, `waycarbon.gupy.io` — fora do escopo do PDF).
- API: `POST https://santander.wd3.myworkdayjobs.com/wday/cxs/santander/SantanderCareers/jobs`
- 1051 vagas no mundo. Facetas: `jobFamilyGroup`, `workerSubType`, `timeType`, `hiringCompany`, `locationMainGroup` (→ `locationCountry`, regiões).
- **Filtros na fonte**:
  - País: `locationMainGroup > locationCountry` = "Brazil" (321 vagas) — ler o id nas `facets` e mandar em `appliedFacets.locationCountry`.
  - TI: `jobFamilyGroup` ∈ { Software Engineering (24), Data Analytics & Models (23), Technology Risk & Cybersecurity (18),
    Product & IT Project Management (14), Systems Infrastructure & Communication Platforms (9), Service & Delivery Management (11),
    Incidents & Problems Management (10) } (contagens mundiais).
  - Depois filtrar `locationsText` contendo "CAMPINAS" (ou cidades RMC).
- 2026-12-08: Campinas = 4 vagas (só 1 tech: "SSD Brasil - IT Analyst I (Suporte) - PcD"); resto agência.
- Prioridade: média-baixa.

### Unilever ⚠️ — Radancy (TMP)
- https://careers.unilever.com/search-jobs/<cidade> (HTML server-side, mesmo layout Radancy da Synopsys:
  `#search-results-list li`, `#search-results[data-total-results]`). Banner OneTrust ("optanon").
- 2026-12-08: Campinas 0; **Valinhos 2** (Auxiliar de Produção, Operador CNC — fábrica). **0 tech.** Prioridade: baixa.

### PepsiCo — iCIMS (a verificar)
- https://www.pepsicojobs.com/main/ — scripts de `icims.tools`/appcast → ATS **iCIMS**.
- **API JSON pública** (plataforma Jibe/Google): `GET https://www.pepsicojobs.com/api/jobs?location=Brazil&limit=100&page=1`
  → `totalCount`, `jobs[].data` com `req_id`, `title`, `description`, `city`, `country`, `category`, `apply_url`…
- Busca HTML: `/main/jobs?location=Campinas&stretch=50&stretchUnit=KILOMETERS` (filtros Job Function / Locations / Country / Location-Free).
- 2026-12-08: Brasil 41 vagas (fábrica/vendas); Campinas raio 50 km → só devolve remotas de outros países. **0 na RMC.** Prioridade: baixa.

### DHL ✅ — Phenom People ⭐ (tem TI em Campinas — Viracopos)
- https://careers.dhl.com/global/en/search-results?keywords=Campinas
- Dados prontos no HTML: `window.phApp.ddo.eagerLoadRefineSearch` → `totalHits`, `data.jobs[]` com
  `title`, `city`, `state`, `country`, `cityStateCountry`, `category` (**"IT"**, "Operations"…), `jobSeqNo`, `jobId`, `reqId`, `postedDate`, `applyUrl`, `businessUnit`.
  → dá para fazer com `requests` + regex no `phApp.ddo = {...};` do HTML (sem Playwright).
- Seletores HTML (se precisar): card `li.jobs-list-item`; link `[data-ph-at-id=job-link]`.
- URL da vaga: `https://careers.dhl.com/global/en/job/<jobSeqNo>/<slug>` (ou usar `applyUrl`).
- 2026-12-08: Campinas **15 vagas**; tech: *Analista Funcional de Sistemas IV – Oracle ERP*, *Estagiário de Engenharia de Dados* (category IT),
  *Supervisão de Tecnologia da Informação* (IT), *Analista de Suporte de Aeroportos III*. Resto comex/logística.
- **Filtro na fonte**: `keywords=Campinas` (+ outras cidades RMC) e manter só `category == "IT"` → não lota o Gemini.
- Prioridade: **média-alta**.


### FedEx ⚠️ — a mapear
- https://careers.fedex.com/jobs?location=Campinas → o parâmetro `location` **é ignorado** (mostra 3091 vagas, EUA). Precisa achar o filtro/API certo.

---

## PENDENTES (do PDF, ainda não mapeados)
UPS, Magazine Luiza, Raízen, International Paper, Tetra Pak, White Martins (Linde), DuPont, Pirelli, Aché (portal certo),
EMS, Cargill (SuccessFactors — `careers.cargill.com`), NTT Data, Atos/Eviden, Mercedes-Benz (`jobs.mercedes-benz.com`), FedEx (filtro).
Já sabidos: Itaú, ClearSale, Movile, Sofist, Icaro (Gupy), Syngenta, Serasa (SmartRecruiters), HP, Bayer, Broadcom, Cadence, Santander (Workday),
Merck, DHL (Phenom), Nestlé, BASF (SuccessFactors), Unilever, Synopsys (Radancy), PepsiCo (Jibe API), Suzano, Assertiva, Eurofarma (Gupy).

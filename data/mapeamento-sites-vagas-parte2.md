# Mapeamento de sites de vagas — Parte 2 (empresas restantes do PDF)

> Levantado em 2026-12-09, com `requests` (sem navegador) e o Chrome nos sites que montam a página via JavaScript.
> Continuação de `data/mapeamento-sites-vagas.md` (parte 1: receitas por ATS e as 20 empresas já codadas).
> Regras de sempre: filtrar país/região **na fonte**, empresa não-tech passa por `eh_rmc` **e** `eh_tech`,
> `url_vaga` estável (chave de deduplicação), preferir API a Playwright.

## ✅ Status em 2026-12-09 — codados

| Scraper | Fonte | Regra | Vagas no 1º teste |
|---|---|---|---|
| Agibank | Greenhouse `agibank` | **todas** da RMC (o funil decide) | 33 |
| Ems | izirh (`izirh_vagas`), URL `https://gruponc.izirh.io/vagas/<id>` | RMC + tech | 1 |
| Cargill | Radancy AJAX com faceta Brazil (`radancy_facet_vagas`, id `3469034`) | RMC + tech | 4 (Software Engineer em Campinas) |
| Nttdata | Phenom "Brazil" | RMC ou remoto/sem cidade (exclui banco de talentos) | 3 |
| Fedex | Workday LAC, Brazil | RMC + tech | 0 |
| Whitemartins | VAGAS.com (`vagascom_vagas`) | RMC + tech | 0 |
| Raizen | Gupy `genteraizen` | RMC + tech | 0 |
| Ache | Gupy `vagasache` | RMC + tech | 0 |
| Sofist | Gupy `vemprasofist` | RMC + remoto, sem banco/radar de talentos | 0 |
| Tetrapak | SuccessFactors CSB `en_GB`, Brazil | RMC + tech, sem talent pool | 0 |

| Ups | Phenom `jobs-ups.com/ccsa/pt` (lang `pt_ccsa`, country `ccsa`), "Brazil" | RMC + tech | 0 (30 no Brasil: Itajaí, SP, Itapevi) |
| Pirelli | Portal LG `prl-prd-pc.lg.com.br/.../Busca/Vagas` (HTML; `div.vaga`) | RMC + tech; local pelo título ou pelo filtro "Município" | 0 (2 em Campinas, de operação) |

Todos têm teste unitário. Os que costumam dar 0 estão em `SCRAPERS_SEM_ALERTA` (o Agibank não está).
**Revisão com o usuário (2026-12-09):** Movile, DuPont, International Paper e Atos/Eviden confirmados **sem vagas**.
**Mercedes-Benz (codado):** Gupy `mercedes-benz_cars.gupy.io`, RMC + tech, sem banco de talentos (hoje só há 2 bancos de
talentos em SP → 0). O `_` no subdomínio faz o `ssl` do Python recusar o wildcard `*.gupy.io`; `gupy_vagas` usa
`_GupyUnderscoreAdapter`, que continua verificando o certificado, mas compara com o nome equivalente sem `_`.
**Magalu não foi codado (testado também com Playwright: o AJAX dá 403 no navegador headless; o site bloqueia automação de propósito e não vamos burlar):** o `admin-ajax.php` (única busca filtrada por cidade) responde **403 do nginx** para qualquer
cliente que não seja um navegador, e a página não vem filtrada do servidor. Só daria com Playwright (pesado na VPS) e,
na RMC, só há vaga de loja ou CD.
**Cargill (atualização):** a palavra-chave da URL não filtra, mas a faceta de país funciona. Em Campinas há 13 vagas,
4 delas de Software Engineer.

## Resumo — o que vale codar (levantamento original)

| Prioridade | Empresa | ATS / fonte | Helper em `_ats.py` | Hoje na RMC | Tech na RMC |
|---|---|---|---|---|---|
| ⭐ **Alta** | **Agibank** | Greenhouse `agibank` | `greenhouse_vagas` (já existe) | 33 (Campinas) | ~14 |
| Média | **EMS (Grupo NC)** | izirh (API própria) | **novo** `izirh_vagas` | 1 (Hortolândia) | 1 (SAP Basis) |
| Baixa | FedEx | Workday `FXE-LAC_External_Career_Site` | `raspar_workday` | 2 (Campinas/Viracopos) | 0 |
| Baixa | White Martins | VAGAS.com (HTML) | **novo** `vagascom_vagas` | 1 (Vinhedo) | 0 |
| Baixa | Raízen | Gupy `genteraizen` | `raspar_gupy` | 5 (Indaiatuba, Campinas, Paulínia) | 0 |
| Baixa | Tetra Pak | SuccessFactors CSB (`en_GB`!) | `successfactors_csb_vagas` | 3 (Monte Mor) | 0 |
| Baixa | NTT Data | Phenom `careers.nttdata.com` | `phenom_vagas` | 0 (38 no Brasil) | — |
| Baixa | Aché | Gupy `vagasache` | `raspar_gupy` | 0 (49 no Brasil) | — |
| Baixa | Sofist | Gupy `vemprasofist` | `raspar_gupy` | 0 (2 "Radar de Talentos" remotos) | — |
| ⚠️ A investigar | Magazine Luiza | WordPress próprio (`carreiras.magazineluiza.com.br`) | `get_html` | ? | ? |
| ⚠️ A investigar | Cargill | Radancy (`careers.cargill.com`) | `radancy_vagas` | ? | ? |
| ❌ Não codar | DuPont, International Paper, Atos/Eviden, UPS, Mercedes-Benz, Pirelli, Movile | — | — | 0 | — |

Sugestão: codar **Agibank** e **EMS** já; as de prioridade baixa entram em `SCRAPERS_SEM_ALERTA` (0 é o normal).

---

## ⭐ Agibank — Greenhouse (sede em Campinas)

- Site: https://carreiras.agibank.com.br/ → board Greenhouse **`agibank`**.
- API pública: `GET https://boards-api.greenhouse.io/v1/boards/agibank/jobs` → `jobs[]` com `id`, `title`, `location.name`, `absolute_url`.
- URL da vaga: `absolute_url` = `https://job-boards.greenhouse.io/agibank/jobs/<id>`.
- 2026-12-09: **103 vagas**, **33 em "Campinas, São Paulo, Brasil"**. O resto é loja ou correspondente em cidades do país inteiro
  (`location.name` com várias UFs separadas por `;`).
- Campinas tem muita vaga tech: Senior/Specialist Backend Software Engineer, Engenheiro de Dados Sr, Cientista de Dados Sr (×3),
  Senior Software Tester, Salesforce Engineer, Analista de Dados/IA, Product Owner…
- **Regra sugerida:** `eh_rmc(location.name)` **e** (`eh_tech(title)` ou título com "Produto/Product/PO").
  Com só `eh_tech` são ~14; com produto, ~20. O resto é contábil, FP&A, atendimento, vendas e aprendiz.
  - Alternativa: aceitar todas as 33 da RMC e deixar o funil decidir. Agora cada vaga só vai uma vez para a Gemini, então o custo é único.
- Modelo de trabalho: não vem na API (só no texto da vaga) → `"Não informado"` (ou ler `content` com `?content=true`).

## EMS (Grupo NC) — izirh

- Portal: https://grupoems.com/trabalhe-conosco/ → botão "Consulte as vagas disponíveis" → **https://gruponc.izirh.io/**
  (página React; a lista fica na seção "Oportunidades" da própria home).
- ATS **izirh**: API única com "comandos", sem login. Precisa de 2 chamadas:
  1. `GET https://izi-api-v2.izirh.io/api/subdomains/gruponc.izirh.io` → JSON com **`tenantId`** (hoje `LZ0cwR3nhas3eUUylY8A`).
  2. `POST https://izi-api.izirh.io/api/sertec-ms-candidates`
     body: `{"command":"get_available_vacancies","payload":{"subdomain":"gruponc.izirh.io","companyId":"<tenantId>","orderBy":{"name":"name","order":"asc"}}}`
     → `result.data[]` com `id` (uuid), `name`, `city`, `state`, `workModel.name` ("Presencial"…), `typeContraction.name`, `pcd`;
     `result.vacanciesNumber`, `offset`, `limit` (50) → paginar por `offset` se passar de 50.
  - Headers usados: `Origin`/`Referer: https://gruponc.izirh.io`, `Content-Type: application/json`.
  - O payload também aceita filtros `cities`, `workModels`, `typesContraction`, `textSearch`, `pcdOnly`.
- 2026-12-09: **1 vaga — "Especialista SAP Basis", Hortolândia-SP, Presencial** (tech, RMC ✅).
- ⚠️ **TODO antes de codar:** confirmar o formato da URL pública da vaga (provável `https://gruponc.izirh.io/<algo>/<id>`).
  Abrir a vaga no Chrome e copiar a URL. O `id` é estável.
- Regra sugerida: `eh_rmc(city)` + `eh_tech(name)` (a EMS tem fábrica e P&D em Hortolândia: muita vaga de produção).
- Helper novo sugerido: `izirh_vagas(subdominio)` em `_ats.py` (outras empresas usam izirh).

## FedEx — Workday (site LAC)

- `careers.fedex.com` ignora o filtro `location` (mostra os EUA). O caminho certo é o Workday da América Latina:
  `https://fedex.wd1.myworkdayjobs.com/FXE-LAC_External_Career_Site`.
- API: `POST /wday/cxs/fedex/FXE-LAC_External_Career_Site/jobs`. Facetas: `Location_Country` ("Brazil"), `Location_Region_State_Province`, `jobFamilyGroup`.
- 2026-12-09: Brasil **31** vagas, Campinas **2** — "Jovem Aprendiz" (`BRCPQT8 Campinas`) e "Pessoa Despachante Aduaneira" (`BRVCPA` = Viracopos). Nada tech.
- Receita: `raspar_workday(filtros_por_nome={"Brazil"}, aceitar=lambda j: eh_rmc(j["locationsText"]) and eh_tech(j["title"]))`.
  O `locationsText` vem como `FXE-LAC/BRVCPA/VCPA Campinas` → o `eh_rmc` pega.

## White Martins (Linde) — VAGAS.com

- Site: https://www.whitemartins.com.br/carreiras → "Acesse nossas vagas" → **https://trabalheconosco.vagas.com.br/white-martins**
- Lista completa (HTML server-side, `requests` funciona): `https://trabalheconosco.vagas.com.br/white-martins/oportunidades?pagina=N`
  - Itens: `a[href*='/oportunidade/']` → texto tem título, "(N vaga)", "Cidade, UF", nível.
  - URL da vaga: `https://trabalheconosco.vagas.com.br/white-martins/oportunidade/<slug>/<id>`.
  - Paginação: links `?pagina=2`, `?pagina=3` (25 vagas, ~9 por página).
- 2026-12-09: 25 vagas; RMC: **1** — "Técnico(a) Manutenção - Vinhedo/SP". Nada tech.
- Helper novo sugerido: `vagascom_vagas(slug)` (o VAGAS.com é usado por várias empresas brasileiras).

## Raízen — Gupy

- https://carreiras.raizen.com.br/ redireciona para raizen.com.br; os links "ver vagas" vão para **`genteraizen.gupy.io`**.
- 2026-12-09: 255 vagas; RMC 5 (Indaiatuba 3, Campinas 1, Paulínia 1): atendentes Shell Select e operação. **0 tech.**
- Receita: `raspar_gupy("Raízen", "genteraizen", lambda j: eh_rmc(gupy_cidade(j)) and eh_tech(j["title"], j.get("department")))`.

## Tetra Pak — SuccessFactors CSB

- https://jobs.tetrapak.com/ (CSB). ⚠️ **O `locale` tem que ser `en_GB`**: com `pt_BR`/`en_US` a API devolve 0.
- `successfactors_csb_vagas("https://jobs.tetrapak.com", locale="en_GB")` → 194 vagas no mundo, 12 no Brasil.
  `jobLocationShort` vem como `"Monte Mor, São Paulo, Brazil    "` (strip!).
- RMC: fábrica de **Monte Mor** — 3 vagas (2× Talent Pool PCD, Warehouse Operator). **0 tech.**
- Testar `facet_filters={"jobLocationCountry": ["Brazil"]}` com `en_GB` (não testei) para não baixar o mundo todo.

## NTT Data — Phenom

- https://www.nttdata.com/global/en/careers → **https://careers.nttdata.com/global/en** (Phenom).
- `phenom_vagas("https://careers.nttdata.com/global/en", "Brazil")` → 38 vagas: São Paulo 22, Rio 7, Uberlândia 4, "Anytown (DT)" 3, sem cidade 2.
- Campinas: 0. Todas são tech (consultoria de TI). Se aceitar **remoto Brasil**: investigar se "Anytown (DT)"/sem cidade = remoto.
- (Existe também `nttglobaldatacenters.wd501.myworkdayjobs.com`, a divisão de data centers, que é outra empresa.)

## Aché — Gupy

- Portal certo: **`vagasache.gupy.io`** (o `ache.gupy.io` está vazio). Página institucional: https://www.ache.com.br/trabalhe-no-ache/
- 2026-12-09: 49 vagas, **0 na RMC** (Guarulhos, São Paulo, Cabo de Santo Agostinho…). Receita Gupy pronta (RMC + tech).

## Sofist — Gupy

- Portal: **`vemprasofist.gupy.io`** (o antigo `sofist.gupy.io` dá 404; sofist.com.br não respondeu daqui).
- 2026-12-09: só 2 itens "Radar de Talentos" (Backoffice e Tech), remotos → o filtro de "banco/radar de talentos" zera.
- Receita igual a ClearSale/Icaro: RMC + remoto, excluindo título com "banco de talentos" ou "radar de talentos".

## ⚠️ Magazine Luiza — site próprio (WordPress)

- https://carreiras.magazineluiza.com.br/encontre-sua-vaga/ — formulário GET com
  `q` (texto), `local` (ex.: `CAMPINAS-SP`), `area` (`escritorios` / `logistica` / `lojas`), `tipo` (`pcd`), `empresa` (ids), `pg` (página).
  Cidades vêm de `wp-admin/admin-ajax.php?action=get_cidades`.
- Vaga: `https://carreiras.magazineluiza.com.br/vagas/<id>/`. O texto do card é tipo "ASSISTENTE DE LOJA MAGAZINE LUIZA - ITAU DE MINAS / MG".
- ⚠️ Via `requests`, `?local=CAMPINAS-SP` e `?area=escritorios` devolveram os mesmos "549 vagas": o filtro parece ser
  aplicado por JS/AJAX. **TODO:** abrir no Chrome, filtrar e capturar a chamada `admin-ajax.php` da busca.
- Tech do Magalu (Luizalabs) concentra-se em SP/Franca; na RMC deve haver só loja e CD. Prioridade baixa.

## ⚠️ Cargill — Radancy

- https://careers.cargill.com/en (Radancy: chamada `search-jobs/SetSearchRequestGeoLocation`; chat Paradox "Olivia").
- `radancy_vagas("https://careers.cargill.com", termo)` devolve as **mesmas 30 vagas do mundo** para "Campinas" e "Brazil":
  aqui o termo **não filtra**. Precisa da URL com faceta de local do Radancy
  (`/en/search-jobs/<termo>/<orgId>/1/<código-do-local>`). **TODO:** filtrar "Brazil" no site e copiar a URL gerada.
- Brasil apareceu 2× na amostra. Cargill tem escritório em São Paulo e unidades agro; RMC improvável. Prioridade baixa.

## ❌ Sem vagas na região / não vale codar agora

| Empresa | ATS | O que achei (2026-12-09) |
|---|---|---|
| DuPont | Workday `dupont.wd5` / site `Jobs` | 188 vagas no mundo, nenhuma faceta Brasil; `searchText:"Brazil"` → 0 |
| International Paper | Oracle Recruiting Cloud (`jobs.internationalpaper.com`, siteNumber `CX_1`) | 467 vagas, facet de locais só EUA/México |
| Atos / Eviden | SuccessFactors clássico `jobs.atos.net` | 435 vagas, nenhuma no Brasil (`locationsearch=Brazil` → 0) |
| UPS | Phenom `jobs-ups.com/global/en` | Brasil 29 (Itajaí, São Paulo, Itapevi), RMC 0 |
| Mercedes-Benz | API `jobs.api.mercedes-benz.com/search` | 2843 vagas (quase só Alemanha); filtro de país não funciona e a API dá timeout/SSL com muitas chamadas. Fábrica de Campinas foi para a Sany; caminhões no Brasil = Daimler Truck (outro site) |
| Pirelli | SuccessFactors CSB `jobs.pirelli.com` (`en_GB`) | 153 vagas: Itália, Alemanha, Reino Unido; **nenhuma do Brasil**. Pirelli Brasil divulga em outro canal (anúncio visto no FluidJobs) — não encontrado |
| Movile | — | `movile.gupy.io` 404 e movile.com sem resposta; nenhum portal atual achado |

---

## Lições novas para os helpers

1. **SuccessFactors CSB depende do `locale`.** A API só lista vagas publicadas no idioma pedido:
   - Tetra Pak e Pirelli: só `en_GB`.
   - BASF: `pt_BR` → 9 vagas no Brasil, `en_US` → 15.
   - **Corrigido em 2026-12-09:** o `Basf.py` agora busca em `pt_BR` e `en_US` e junta pelo `id`.
   - A CNH dá o mesmo resultado nos dois idiomas (OK).
   - O nome da faceta de país também muda com o idioma: `Brasil` em pt_BR, `Brazil` em en_US.
2. **Radancy:** a palavra-chave na URL nem sempre filtra (Cargill). Conferir se o total muda; senão, usar a faceta de local.
3. **izirh** e **VAGAS.com** são ATS brasileiros que valem um helper próprio, porque outras empresas da região também usam.

"""
Helpers compartilhados para ATS (sistemas de recrutamento) que expõem JSON.

Em vez de abrir navegador (Playwright) e depender de classes CSS que mudam,
lemos direto os dados que o próprio site usa. Mais rápido, menos RAM e não
quebra quando o layout muda.

- Gupy:    dados embutidos no HTML (<script id="__NEXT_DATA__">)
- Workday: API JSON POST /wday/cxs/<tenant>/<site>/jobs
"""
import json
import re

import requests
import requests.adapters

from config.settings import SCRAPER_CONFIG

TIMEOUT = 30
HEADERS = {
    "User-Agent": SCRAPER_CONFIG.get("user_agent", "Mozilla/5.0"),
    "Accept": "application/json, text/html;q=0.9",
    # Inglês de propósito: Workday/Oracle traduzem nomes de faceta ("Brazil" vira "Brasil" em pt-BR),
    # e os filtros por nome dependem do nome em inglês.
    "Accept-Language": "en-US,en;q=0.9",
}

# Normalização do modelo de trabalho (valores usados no resto do projeto)
MODELOS = {
    "on-site": "Presencial", "onsite": "Presencial", "presencial": "Presencial",
    "hybrid": "Híbrido", "híbrido": "Híbrido", "hibrido": "Híbrido",
    "remote": "Remoto", "remoto": "Remoto",
}


def modelo_trabalho(valor, padrao="Não informado"):
    if not valor:
        return padrao
    return MODELOS.get(str(valor).strip().lower(), padrao)


# --------------------------------------------------------------------------
# Contagem de vagas "brutas" (antes dos filtros de região/tech)
# O alerta de scraper vazio só deve disparar quando o SITE voltou 0 vagas (scraper quebrado),
# não quando havia vagas mas nenhuma de tech na região. Cada helper que busca a lista do ATS
# soma aqui o que recebeu; app.py e a DAG zeram antes de cada scraper e leem depois.
# None = o scraper não passou por nenhum helper contado (aí 0 coletadas continua alertando).
# --------------------------------------------------------------------------
_brutas = None
_falhou = False  # alguma busca deu erro no meio: o "0 vagas" pode ser falso -> não limpar, alertar


def zerar_brutas():
    global _brutas, _falhou
    _brutas, _falhou = None, False


def houve_falha():
    return _falhou


def somar_brutas(n):
    """Para scrapers com busca própria (sem helper): informar quantas vagas o site devolveu antes do filtro."""
    global _brutas
    _brutas = (_brutas or 0) + int(n)


def vagas_brutas():
    return _brutas


def _conta_brutas(func):
    import functools

    @functools.wraps(func)
    def envolvida(*args, **kwargs):
        resultado = _marca_falha(func)(*args, **kwargs)
        if isinstance(resultado, list):
            somar_brutas(len(resultado))
        return resultado
    return envolvida


def _marca_falha(func):
    import functools

    @functools.wraps(func)
    def envolvida(*args, **kwargs):
        global _falhou
        try:
            return func(*args, **kwargs)
        except Exception:
            _falhou = True
            raise
    return envolvida


# --------------------------------------------------------------------------
# Gupy
# --------------------------------------------------------------------------
_NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)


class _GupyUnderscoreAdapter(requests.adapters.HTTPAdapter):
    """Verifica o certificado TLS contra `nome_cert` (ver gupy_vagas)."""

    def __init__(self, nome_cert, **kwargs):
        self.nome_cert = nome_cert
        super().__init__(**kwargs)

    def init_poolmanager(self, *args, **kwargs):
        kwargs["assert_hostname"] = self.nome_cert
        super().init_poolmanager(*args, **kwargs)


@_conta_brutas
def gupy_vagas(subdominio):
    """Retorna a lista crua de vagas de https://<subdominio>.gupy.io/ (todas, sem paginação)."""
    url = f"https://{subdominio}.gupy.io/"
    sessao = requests.Session()
    if "_" in subdominio:
        # Ex.: mercedes-benz_cars.gupy.io. O certificado *.gupy.io é válido, mas o `ssl` do Python
        # recusa casar wildcard com '_' no nome (o navegador aceita). A cadeia do certificado continua
        # sendo verificada normalmente; só o nome comparado vira um equivalente sem '_'.
        sessao.mount(url, _GupyUnderscoreAdapter(f"{subdominio.replace('_', '-')}.gupy.io"))
    resp = sessao.get(url, headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    m = _NEXT_DATA.search(resp.text)
    if not m:
        raise RuntimeError(f"__NEXT_DATA__ não encontrado em {url}")
    dados = json.loads(m.group(1))
    return dados["props"]["pageProps"].get("jobs") or []


def gupy_para_vaga(empresa, subdominio, job):
    """Converte uma vaga crua da Gupy para o contrato do projeto."""
    end = (job.get("workplace") or {}).get("address") or {}
    cidade = (end.get("city") or "").strip()
    uf = (end.get("stateShortName") or "").strip()
    tipo = (job.get("workplace") or {}).get("workplaceType")
    if cidade:
        localizacao = f"{cidade} - {uf}" if uf else cidade
    else:
        localizacao = "Remoto" if tipo == "remote" else "Não informado"
    return {
        "empresa": empresa,
        "titulo": (job.get("title") or "").strip(),
        "localizacao": localizacao,
        "modelo_trabalho": modelo_trabalho(tipo),
        # Mesmo formato de URL que o scraper antigo salvava (mantém a deduplicação)
        "url_vaga": f"https://{subdominio}.gupy.io/jobs/{job['id']}?jobBoardSource=gupy_public_page",
    }


def gupy_cidade(job):
    return (((job.get("workplace") or {}).get("address") or {}).get("city") or "").strip()


def gupy_tipo(job):
    return (job.get("workplace") or {}).get("workplaceType")


def raspar_gupy(empresa, subdominio, aceitar):
    """
    Scraper Gupy genérico.
    `aceitar(job) -> bool` decide se a vaga entra (regra de negócio de cada empresa).
    """
    print(f"Iniciando scraper Gupy da {empresa} em https://{subdominio}.gupy.io/ (via __NEXT_DATA__)")
    try:
        jobs = gupy_vagas(subdominio)
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da {empresa}: {e}")
        return []

    print(f"{len(jobs)} vagas publicadas no total. Aplicando filtro...")
    vagas = []
    for job in jobs:
        if not aceitar(job):
            continue
        vaga = gupy_para_vaga(empresa, subdominio, job)
        vagas.append(vaga)
        print(f"  [VAGA VÁLIDA] {vaga['titulo']} ({vaga['localizacao']}) -> {vaga['modelo_trabalho']}")

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


# --------------------------------------------------------------------------
# Workday
# --------------------------------------------------------------------------
def _workday_endpoint(host, tenant, site):
    return f"https://{host}/wday/cxs/{tenant}/{site}/jobs"


def _achatar_facetas(facets):
    """Workday aninha facetas (ex.: locationMainGroup > locationCountry). Devolve (param, descricao, id)."""
    saida = []
    for f in facets or []:
        for v in f.get("values") or []:
            if "values" in v:  # grupo aninhado
                for w in v["values"]:
                    saida.append((v.get("facetParameter"), w.get("descriptor", ""), w.get("id")))
            else:
                saida.append((f.get("facetParameter"), v.get("descriptor", ""), v.get("id")))
    return saida


def workday_facetas(host, tenant, site, nomes):
    """
    Descobre os ids de faceta pelo NOME (ex.: {"Brazil", "Indaiatuba"}), em tempo de execução.
    Assim, se o Workday trocar os ids, o scraper não quebra.
    Retorna dict pronto para `appliedFacets`: {param: [ids]}.
    """
    resp = requests.post(
        _workday_endpoint(host, tenant, site),
        json={"appliedFacets": {}, "limit": 1, "offset": 0, "searchText": ""},
        headers=HEADERS, timeout=TIMEOUT,
    )
    resp.raise_for_status()
    alvo = {n.lower() for n in nomes}
    aplicadas = {}
    for param, descricao, fid in _achatar_facetas(resp.json().get("facets")):
        if descricao.strip().lower() in alvo and param and fid:
            aplicadas.setdefault(param, []).append(fid)
    return aplicadas


@_conta_brutas
def workday_vagas(host, tenant, site, applied_facets, search_text=""):
    """Busca todas as vagas (paginando de 20 em 20) com os filtros aplicados na fonte."""
    vagas, offset, total = [], 0, None
    while True:
        resp = requests.post(
            _workday_endpoint(host, tenant, site),
            json={"appliedFacets": applied_facets, "limit": 20, "offset": offset, "searchText": search_text},
            headers=HEADERS, timeout=TIMEOUT,
        )
        resp.raise_for_status()
        dados = resp.json()
        if total is None:
            total = dados.get("total", 0)  # o Workday só manda o total na 1ª página
        lote = dados.get("jobPostings") or []
        vagas.extend(lote)
        offset += 20
        if not lote or offset >= total:
            break
    return vagas


def _workday_locais(host, tenant, site, job):
    """Detalhe da vaga: junta local principal + adicionais (ex.: 'Campinas, Brazil / Sao Paulo, Brazil')."""
    try:
        resp = requests.get(f"https://{host}/wday/cxs/{tenant}/{site}{job.get('externalPath', '')}",
                            headers=HEADERS, timeout=TIMEOUT)
        resp.raise_for_status()
        info = resp.json().get("jobPostingInfo") or {}
        locais = [info.get("location")] + list(info.get("additionalLocations") or [])
        return " / ".join(l for l in locais if l)
    except Exception as e:
        print(f"    ⚠️ Não foi possível detalhar locais de '{job.get('title')}': {e}")
        return None


def raspar_workday(empresa, host, tenant, site, idioma, filtros_por_nome, aceitar, modelo_padrao=None,
                   query_url="", modelo_se_ausente="Presencial"):
    """
    Scraper Workday genérico.
    - filtros_por_nome: nomes de faceta a aplicar na fonte (ex.: {"Brazil"}).
    - aceitar(job) -> bool: regra de negócio da empresa (cidade etc.).
    - modelo_padrao: força um modelo (ex.: Toyota sempre "Híbrido") ou função job -> modelo|None;
      se der None/vazio, usa o remoteType da vaga.
    - modelo_se_ausente: modelo quando a vaga não informa remoteType.
    - query_url: query string anexada à URL da vaga (mantém o formato salvo pelo scraper antigo).
    """
    print(f"Iniciando scraper Workday da {empresa} em https://{host}/{idioma}/{site} (via API)")
    try:
        facetas = workday_facetas(host, tenant, site, filtros_por_nome)
        if not facetas:
            print(f"❌ Nenhuma faceta encontrada para {sorted(filtros_por_nome)} — abortando para não baixar vagas do mundo todo.")
            return []
        print(f"Filtros aplicados na fonte: {facetas}")
        jobs = workday_vagas(host, tenant, site, facetas)
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da {empresa}: {e}")
        return []

    print(f"{len(jobs)} vagas retornadas pelo filtro. Aplicando regras...")
    vagas = []
    for job in jobs:
        # Vagas com várias cidades vêm como "2 Locations": busca o detalhe para saber quais são
        if re.fullmatch(r"\d+\s+(Locations|Locais|Localidades)", (job.get("locationsText") or "").strip(), re.I):
            job["locationsText"] = _workday_locais(host, tenant, site, job) or job["locationsText"]
        if not aceitar(job):
            print(f"    ❌ Rejeitada (local não aceito: {job.get('locationsText')})")
            continue
        sufixo = f"?{query_url}" if query_url else ""
        vaga = {
            "empresa": empresa,
            "titulo": (job.get("title") or "").strip(),
            "localizacao": job.get("locationsText") or "Não informado",
            "modelo_trabalho": (modelo_padrao(job) if callable(modelo_padrao) else modelo_padrao)
                               or modelo_trabalho(job.get("remoteType"), modelo_se_ausente),
            "url_vaga": f"https://{host}/{idioma}/{site}{job.get('externalPath', '')}{sufixo}",
        }
        vagas.append(vaga)
        print(f"  [VAGA VÁLIDA] {vaga['titulo']} ({vaga['localizacao']}) -> {vaga['modelo_trabalho']}")

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


# --------------------------------------------------------------------------
# Utilitários comuns
# --------------------------------------------------------------------------
@_marca_falha
def get_html(url, **kwargs):
    """GET simples devolvendo BeautifulSoup (para sites que já entregam o HTML pronto)."""
    from bs4 import BeautifulSoup

    resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT, **kwargs)
    resp.raise_for_status()
    return BeautifulSoup(resp.text, "html.parser")


def slugify(texto):
    """'Analista Sênior (Híbrido - Campinas)' -> 'analista-senior-hibrido-campinas'."""
    import unicodedata

    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    texto = re.sub(r"[^a-z0-9\s-]", "", texto)
    return re.sub(r"[\s-]+", "-", texto).strip("-")


def log_vaga(vaga):
    print(f"  [VAGA VÁLIDA] {vaga['titulo']} ({vaga['localizacao']}) -> {vaga['modelo_trabalho']}")


# --------------------------------------------------------------------------
# SmartRecruiters (API pública)
# --------------------------------------------------------------------------
@_conta_brutas
def smartrecruiters_vagas(company_id, **filtros):
    """
    Todas as vagas de uma empresa no SmartRecruiters, com filtros na fonte
    (ex.: country="br", city="Campinas"). Pagina de 100 em 100.
    """
    vagas, offset = [], 0
    while True:
        resp = requests.get(
            f"https://api.smartrecruiters.com/v1/companies/{company_id}/postings",
            params={**filtros, "limit": 100, "offset": offset}, headers=HEADERS, timeout=TIMEOUT,
        )
        resp.raise_for_status()
        dados = resp.json()
        lote = dados.get("content") or []
        vagas.extend(lote)
        offset += 100
        if not lote or offset >= dados.get("totalFound", 0):
            return vagas


# --------------------------------------------------------------------------
# Greenhouse (API pública de job boards)
# --------------------------------------------------------------------------
@_conta_brutas
def greenhouse_vagas(board):
    resp = requests.get(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs", headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json().get("jobs") or []


# --------------------------------------------------------------------------
# SAP SuccessFactors — Career Site Builder (API interna, precisa de CSRF da página)
# --------------------------------------------------------------------------
@_conta_brutas
def successfactors_csb_vagas(base_url, locale="pt_BR", facet_filters=None, search_path="/search/"):
    """
    Sites "novos" do SuccessFactors (ex.: join.cnh.com, basf.jobs).
    1) GET na página de busca para pegar cookies + CSRFToken
    2) POST /services/recruiting/v1/jobs paginando (pageNumber)
    Retorna a lista de `response` de cada vaga.
    """
    sessao = requests.Session()
    dominio = re.match(r"https?://[^/]+", base_url).group(0)  # a API fica sempre na raiz do domínio
    pagina = sessao.get(f"{base_url}{search_path}", headers=HEADERS, timeout=TIMEOUT)
    pagina.raise_for_status()
    m = re.search(r"CSRFToken\s*=\s*['\"]([^'\"]+)", pagina.text)
    if not m:
        raise RuntimeError(f"CSRFToken não encontrado em {base_url}{search_path}")

    cab = {**HEADERS, "X-CSRF-Token": m.group(1), "Content-Type": "application/json", "Accept": "application/json"}
    vagas, pagina_num = [], 0
    while True:
        corpo = {"locale": locale, "pageNumber": pagina_num, "sortBy": "", "keywords": "", "location": "",
                 "facetFilters": facet_filters or {}, "brand": "", "skills": [], "categoryId": 0,
                 "alertId": "", "rcmCandidateId": ""}
        resp = sessao.post(f"{dominio}/services/recruiting/v1/jobs", json=corpo, headers=cab, timeout=TIMEOUT)
        resp.raise_for_status()
        dados = resp.json()
        lote = [r.get("response") or {} for r in (dados.get("jobSearchResult") or [])]
        vagas.extend(lote)
        if not lote or len(vagas) >= (dados.get("totalJobs") or 0):
            return vagas
        pagina_num += 1


def smartrecruiters_slug(nome):
    """Slug igual ao do SmartRecruiters: acento some, qualquer outro símbolo (inclusive '–') vira '-'."""
    import unicodedata

    saida = []
    for c in unicodedata.normalize("NFKD", nome.lower()):
        if unicodedata.combining(c):
            continue
        saida.append(c if (c.isascii() and c.isalnum()) else "-")
    return re.sub(r"-+", "-", "".join(saida)).lstrip("-")


# --------------------------------------------------------------------------
# Filtros reutilizáveis: região (RMC) e "parece vaga de tech"
# --------------------------------------------------------------------------
CIDADES_RMC = re.compile(
    r"campinas|hortol[aâ]ndia|sumar[eé]|paul[ií]nia|valinhos|vinhedo|indaiatuba|jaguari[uú]na|americana|"
    r"holambra|monte mor|itatiba|nova odessa|santa b[aá]rbara|cosm[oó]polis|artur nogueira|pedreira|"
    r"morungaba|santo ant[oô]nio de posse|engenheiro coelho",
    re.I,
)

# Usado só em empresas grandes NÃO-tech (bancos, farma, bens de consumo, logística),
# para mandar ao funil/Gemini apenas o que tem cara de tecnologia.
TERMOS_TECH = re.compile(
    r"\b(ti|t\.i\.|it|tecnologia|technology|tech|dados|data|software|sistemas?|systems?|desenvolved\w*|developer|"
    r"programador\w*|engenheir[oa] de (software|dados|computa\w+)|analytics|digital|cloud|devops|sre|"
    r"infraestrutura|infrastructure|seguran[çc]a da informa\w+|cyber\w*|security engineer|sap|erp|oracle|"
    r"bi|power ?bi|automa[çc][ãa]o|ia|ai|machine learning|intelig[eê]ncia artificial|suporte t[eé]cnico|"
    r"service desk|help ?desk|redes|network|full[- ]?stack|front[- ]?end|back[- ]?end|mobile|qa|testes?)\b",
    re.I,
)


def eh_rmc(texto):
    return bool(CIDADES_RMC.search(texto or ""))


# Região estendida (decisão de 2026-12-09): RMC + Jundiaí, Sorocaba e Piracicaba — cidades perto de Campinas
# que também evitam ir para a capital. Atibaia ficou de fora. Usada só pelos scrapers novos (os antigos seguem em eh_rmc).
CIDADES_PERTO = re.compile(r"jundia[ií]|sorocaba|piracicaba", re.I)


def eh_regiao(texto):
    return eh_rmc(texto) or bool(CIDADES_PERTO.search(texto or ""))


def eh_banco_talentos(titulo):
    t = (titulo or "").lower()
    return any(x in t for x in ("banco de talentos", "radar de talentos", "talent pool", "talent community"))


def regra_gupy(empresa_tech):
    """
    Regra padrão dos scrapers Gupy novos: região estendida ou remota, sem banco de talentos.
    empresa_tech=True  -> aceita qualquer área (empresa de tecnologia/P&D)
    empresa_tech=False -> só vagas com termo de tecnologia no título/área (eh_tech)
    """
    def aceitar(job):
        if eh_banco_talentos(job.get("title")):
            return False
        if not (eh_regiao(gupy_cidade(job)) or gupy_tipo(job) == "remote"):
            return False
        return empresa_tech or eh_tech(job.get("title"), job.get("department"))
    return aceitar


def eh_tech(*textos):
    return bool(TERMOS_TECH.search(" ".join(t for t in textos if t)))


# --------------------------------------------------------------------------
# Phenom People (API /widgets usada pelo próprio site)
# --------------------------------------------------------------------------
@_conta_brutas
def phenom_vagas(base_url, keywords, lang="en_global", country="global", page_id="page20", tamanho=50):
    """
    Busca no Phenom (ex.: careers.dhl.com, careers.merckgroup.com) via POST /widgets.
    Retorna a lista de vagas (dicts com title, city, country, category, jobSeqNo, applyUrl...).
    """
    sessao = requests.Session()
    cab = {**HEADERS, "Accept": "application/json", "Content-Type": "application/json"}
    sessao.get(f"{base_url}/search-results", params={"keywords": keywords}, headers=HEADERS, timeout=TIMEOUT)
    vagas, inicio = [], 0
    while True:
        corpo = {"lang": lang, "deviceType": "desktop", "country": country, "pageName": "search-results",
                 "ddoKey": "refineSearch", "sortBy": "", "subsearch": "", "from": inicio, "jobs": True,
                 "counts": True, "all_fields": ["category", "country", "city"], "size": tamanho,
                 "clearAll": False, "jdsource": "facets", "isSliderEnable": False, "pageId": page_id,
                 "siteType": "external", "keywords": keywords, "global": True, "selected_fields": {},
                 "locationData": {}}
        dominio = re.match(r"https?://[^/]+", base_url).group(0)
        resp = sessao.post(f"{dominio}/widgets", json=corpo, headers=cab, timeout=TIMEOUT)
        resp.raise_for_status()
        busca = resp.json().get("refineSearch") or {}
        lote = (busca.get("data") or {}).get("jobs") or []
        vagas.extend(lote)
        inicio += len(lote)
        if not lote or inicio >= (busca.get("totalHits") or 0):
            return vagas


# --------------------------------------------------------------------------
# Radancy / TMP (HTML server-side: careers.<empresa>.com/search-jobs/<termo>)
# --------------------------------------------------------------------------
@_conta_brutas
def radancy_vagas(base_url, termo, max_paginas=3):
    """
    Sites Radancy (ex.: careers.synopsys.com, careers.unilever.com).
    Retorna [(titulo, local, url)] lendo #search-results-list li.
    ⚠️ A busca é por palavra-chave e, sem match exato, completa com vagas do mundo todo
    (ordenadas por relevância) → limitar páginas e SEMPRE filtrar o local depois.
    """
    from urllib.parse import quote

    vagas, pagina = [], 1
    while True:
        soup = get_html(f"{base_url}/search-jobs/{quote(termo)}", params={"p": pagina})
        caixa = soup.select_one("#search-results")
        itens = soup.select("#search-results-list li")
        for li in itens:
            a = li.select_one("a[href*='/job/']")
            if not a:
                continue
            titulo = (li.select_one("h2, h3") or a).get_text(" ", strip=True)
            local = li.select_one(".job-location, .job-info, .job-location-search")
            href = a.get("href", "")
            vagas.append((titulo, local.get_text(" ", strip=True) if local else "",
                          href if href.startswith("http") else f"{base_url}{href}"))
        total_paginas = int((caixa.get("data-total-pages") if caixa else None) or 1)
        if not itens or pagina >= min(total_paginas, max_paginas):
            return vagas
        pagina += 1


# --------------------------------------------------------------------------
# Radancy com faceta de local (quando a palavra-chave na URL não filtra, ex.: Cargill)
# --------------------------------------------------------------------------
@_conta_brutas
def radancy_facet_vagas(base_url, facet_id, facet_type, facet_nome, por_pagina=100, max_paginas=5):
    """
    Busca AJAX do Radancy (GET <base>/search-jobs/results) com UMA faceta aplicada
    (ex.: país Brazil = facet_type 2). Os ids são GeoNames, estáveis. Retorna [(titulo, local, url)].
    Para achar o id: no site, inspecionar input.filter-checkbox[data-display="Brazil"] (data-id / data-facet-type).
    """
    from bs4 import BeautifulSoup

    dominio = re.match(r"https?://[^/]+", base_url).group(0)
    vagas, pagina = [], 1
    while True:
        params = {
            "ActiveFacetID": facet_id, "CurrentPage": pagina, "RecordsPerPage": por_pagina, "Distance": 50,
            "RadiusUnitType": 0, "Keywords": "", "Location": "", "ShowRadius": "False", "IsPagination": "True",
            "FacetType": 0, "SortCriteria": 0, "SortDirection": 0, "SearchType": 5,
            "SearchResultsModuleName": "Search Results", "SearchFiltersModuleName": "Search Filters",
            "FacetFilters[0].ID": facet_id, "FacetFilters[0].FacetType": facet_type,
            "FacetFilters[0].Display": facet_nome, "FacetFilters[0].IsApplied": "true", "FacetFilters[0].FieldName": "",
        }
        resp = requests.get(f"{base_url}/search-jobs/results", params=params, timeout=TIMEOUT,
                            headers={**HEADERS, "X-Requested-With": "XMLHttpRequest", "Accept": "application/json"})
        resp.raise_for_status()
        soup = BeautifulSoup(resp.json().get("results") or "", "html.parser")
        itens = soup.select("#search-results-list li")
        for li in itens:
            a = li.select_one("a[href*='/job/']")
            if not a:
                continue
            titulo = (li.select_one("h2, h3") or a).get_text(" ", strip=True)
            local = li.select_one(".job-location, .job-info, .job-location-search")
            href = a.get("href", "")
            vagas.append((titulo, local.get_text(" ", strip=True) if local else "",
                          href if href.startswith("http") else f"{dominio}{href}"))
        caixa = soup.select_one("#search-results")
        total_paginas = int((caixa.get("data-total-pages") if caixa else None) or 1)
        if not itens or pagina >= min(total_paginas, max_paginas):
            return vagas
        pagina += 1


# --------------------------------------------------------------------------
# izirh (ATS brasileiro; ex.: gruponc.izirh.io = Grupo EMS)
# --------------------------------------------------------------------------
@_conta_brutas
def izirh_vagas(subdominio):
    """
    1) GET  izi-api-v2 .../api/subdomains/<subdominio>  -> tenantId
    2) POST izi-api .../api/sertec-ms-candidates {command: get_available_vacancies} (paginando por offset)
    Retorna result.data[] (id, name, city, state, workModel.name, ...). URL pública: https://<subdominio>/vagas/<id>
    """
    cab = {**HEADERS, "Accept": "application/json", "Content-Type": "application/json",
           "Origin": f"https://{subdominio}", "Referer": f"https://{subdominio}/"}
    resp = requests.get(f"https://izi-api-v2.izirh.io/api/subdomains/{subdominio}", headers=cab, timeout=TIMEOUT)
    resp.raise_for_status()
    tenant = resp.json().get("tenantId")
    if not tenant:
        raise RuntimeError(f"tenantId não encontrado para {subdominio}")
    vagas, offset = [], 0
    while True:
        corpo = {"command": "get_available_vacancies",
                 "payload": {"subdomain": subdominio, "companyId": tenant, "offset": offset,
                             "orderBy": {"name": "name", "order": "asc"}}}
        resp = requests.post("https://izi-api.izirh.io/api/sertec-ms-candidates", json=corpo, headers=cab, timeout=TIMEOUT)
        resp.raise_for_status()
        res = resp.json().get("result") or {}
        lote = res.get("data") or []
        vagas.extend(lote)
        offset += len(lote)
        if not lote or offset >= (res.get("vacanciesNumber") or 0):
            return vagas


# --------------------------------------------------------------------------
# VAGAS.com — "trabalhe conosco" (HTML server-side; ex.: trabalheconosco.vagas.com.br/white-martins)
# --------------------------------------------------------------------------
@_conta_brutas
def vagascom_vagas(slug, max_paginas=20):
    """Retorna [(titulo, local, url)] de https://trabalheconosco.vagas.com.br/<slug>/oportunidades?pagina=N."""
    base = "https://trabalheconosco.vagas.com.br"
    vagas, vistas = [], set()
    for pagina in range(1, max_paginas + 1):
        soup = get_html(f"{base}/{slug}/oportunidades", params={"pagina": pagina})
        novos = 0
        for a in soup.select(f"a[href*='/{slug}/oportunidade/']"):
            url = f"{base}{a['href']}" if a["href"].startswith("/") else a["href"]
            if url in vistas:
                continue
            vistas.add(url)
            novos += 1
            linhas = [l.strip() for l in a.get_text("\n", strip=True).split("\n") if l.strip()]
            titulo = linhas[0] if linhas else ""
            local = next((l for l in linhas[1:] if re.fullmatch(r"[^,()]+, [A-Z]{2}", l)), "")
            vagas.append((titulo, local, url))
        if not novos or not soup.select_one(f"a[href*='pagina={pagina + 1}']"):
            return vagas
    return vagas


# --------------------------------------------------------------------------
# Avature (ex.: jobs.siemens.com, kyndryl.avature.net) — feed RSS + página de detalhe
# --------------------------------------------------------------------------
@_conta_brutas
def avature_feed(base_url, termo):
    """
    Feed RSS da busca por palavra-chave: <base>/SearchJobs/<termo>/feed/ -> [(titulo, id_vaga)].
    ⚠️ O feed devolve no máximo 20 itens e não pagina: usar termos específicos (cidade) e conferir o local no detalhe.
    """
    import xml.etree.ElementTree as ET
    from urllib.parse import quote

    resp = requests.get(f"{base_url}/SearchJobs/{quote(termo)}/feed/", headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    itens = []
    for item in ET.fromstring(resp.content).iter("item"):
        link = (item.findtext("link") or "").strip()
        m = re.search(r"/JobDetail/(?:[^/]+/)?(\d+)/?$", link)
        if m:
            itens.append(((item.findtext("title") or "").strip(), m.group(1)))
    if len(itens) >= 20:
        print(f"    ⚠️ Feed Avature com 20 itens para '{termo}' (limite do feed) — pode haver vagas cortadas")
    return itens


def avature_detalhe(base_url, id_vaga):
    """Campos da página da vaga ({'Location': ..., 'Remote type': ...}) e a URL canônica <base>/JobDetail/<id>."""
    url = f"{base_url}/JobDetail/{id_vaga}"
    soup = get_html(url)
    campos = {}
    for rotulo in soup.select(".article__content__view__field__label"):
        valor = rotulo.find_next_sibling()
        if valor:
            campos[rotulo.get_text(strip=True)] = valor.get_text(" ", strip=True)
    return url, campos


def avature_detalhes(base_url, ids, workers=6):
    """
    avature_detalhe() de vários ids em paralelo -> {id: (url, campos)}; id com erro fica de fora (e é logado).
    O Avature responde devagar (~3-4s por página): em série a Kyndryl passava de 7 min, perto do
    execution_timeout de 8 min da task no Airflow.
    """
    from concurrent.futures import ThreadPoolExecutor

    def buscar(id_vaga):
        try:
            return id_vaga, avature_detalhe(base_url, id_vaga)
        except Exception as e:
            print(f"    ⚠️ Detalhe indisponível (id {id_vaga}): {e}")
            return id_vaga, None

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return {i: r for i, r in pool.map(buscar, list(ids)) if r}


# --------------------------------------------------------------------------
# Eightfold (ex.: jobs.eaton.com -> eaton.eightfold.ai) — API /api/pcsx/search
# --------------------------------------------------------------------------
@_conta_brutas
def eightfold_vagas(host, domain, location):
    """Todas as posições da busca por local (paginando pelo 'start'). Precisa do cookie da página /careers."""
    sessao = requests.Session()
    cab = {**HEADERS, "Accept": "application/json"}
    sessao.get(f"https://{host}/careers", headers=HEADERS, timeout=TIMEOUT)
    vagas, inicio = [], 0
    while True:
        resp = sessao.get(f"https://{host}/api/pcsx/search", headers=cab, timeout=TIMEOUT,
                          params={"domain": domain, "query": "", "location": location, "start": inicio,
                                  "sort_by": "relevance"})
        resp.raise_for_status()
        dados = resp.json().get("data") or {}
        lote = dados.get("positions") or []
        vagas.extend(lote)
        inicio += len(lote)
        if not lote or inicio >= (dados.get("count") or 0) or inicio >= 1000:
            return vagas


# --------------------------------------------------------------------------
# SAP SuccessFactors "clássico" (RMK: careers.ey.com, careers.mahle.com) — HTML server-side
# --------------------------------------------------------------------------
@_conta_brutas
def successfactors_rmk_vagas(base_url, params, max_paginas=20):
    """
    GET <base>/search/?<params>&startrow=N, lendo tr.data-row. Retorna [(titulo, local, url)].
    Pagina pelo número de linhas devolvidas até não vir vaga nova.
    """
    dominio = re.match(r"https?://[^/]+", base_url).group(0)
    vagas, vistas, inicio = [], set(), 0
    for _ in range(max_paginas):
        soup = get_html(f"{base_url}/search/", params={"q": "", **params, "startrow": inicio})
        linhas = soup.select("tr.data-row")
        novas = 0
        for tr in linhas:
            a = tr.select_one("a.jobTitle-link")
            if not a:
                continue
            href = a.get("href", "")
            url = href if href.startswith("http") else f"{dominio}{href}"
            if url in vistas:
                continue
            vistas.add(url)
            novas += 1
            local = tr.select_one("span.jobLocation")
            vagas.append((a.get_text(" ", strip=True), local.get_text(" ", strip=True) if local else "", url))
        if not novas:
            break
        inicio += len(linhas)
    return vagas


# --------------------------------------------------------------------------
# Recruitee (ex.: cpqd.recruitee.com) e inhire (ex.: matera.inhire.app) — APIs públicas
# --------------------------------------------------------------------------
@_conta_brutas
def recruitee_vagas(subdominio):
    resp = requests.get(f"https://{subdominio}.recruitee.com/api/offers/", headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json().get("offers") or []


@_conta_brutas
def inhire_vagas(tenant):
    resp = requests.get("https://api.inhire.app/job-posts/public/pages", timeout=TIMEOUT,
                        headers={**HEADERS, "Accept": "application/json", "X-Tenant": tenant})
    resp.raise_for_status()
    return resp.json().get("jobsPage") or []


def avature_modelo(modo, titulo=""):
    """'Fully remote' / 'Partially remote' / 'Hybrid (Remote/Office)' / 'In person' -> modelo do projeto."""
    m = (modo or "").lower()
    if "hybrid" in m or "partially" in m:
        return "Híbrido"
    if "remote" in m or "remot" in (titulo or "").lower():
        return "Remoto"
    return "Presencial"

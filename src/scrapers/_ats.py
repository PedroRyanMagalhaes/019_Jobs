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
# Gupy
# --------------------------------------------------------------------------
_NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)


def gupy_vagas(subdominio):
    """Retorna a lista crua de vagas de https://<subdominio>.gupy.io/ (todas, sem paginação)."""
    url = f"https://{subdominio}.gupy.io/"
    resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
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
def greenhouse_vagas(board):
    resp = requests.get(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs", headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json().get("jobs") or []


# --------------------------------------------------------------------------
# SAP SuccessFactors — Career Site Builder (API interna, precisa de CSRF da página)
# --------------------------------------------------------------------------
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


def eh_tech(*textos):
    return bool(TERMOS_TECH.search(" ".join(t for t in textos if t)))


# --------------------------------------------------------------------------
# Phenom People (API /widgets usada pelo próprio site)
# --------------------------------------------------------------------------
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

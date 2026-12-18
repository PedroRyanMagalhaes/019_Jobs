# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

import requests

from src.scrapers._ats import somar_brutas, HEADERS, TIMEOUT, log_vaga

API = "https://www-api.ibm.com/search/api/v2"


def _corpo(inicio):
    return {
        "appId": "careers", "scopes": ["careers2"],
        "query": {"bool": {"must": []}},
        "post_filter": {"bool": {"must": [{"term": {"field_keyword_05": "Brazil"}}]}},  # filtro Brasil na fonte
        "size": 50, "from": inicio, "lang": "zz", "localeSelector": {}, "sm": {"query": "", "lang": "zz"},
        "_source": ["title", "url", "field_keyword_19", "field_keyword_17", "field_text_01"],
    }


def _classificar(cidade):
    """Mesma regra do scraper antigo: (localizacao, modelo) ou None."""
    c = cidade.lower()
    if "multiple cities" in c:
        return "Várias cidades", "Híbrido"
    if "no city" in c:
        return "Brasil (Remoto)", "Híbrido"
    if "hortolandia" in c or "hortolândia" in c:
        return "Hortolândia", "Presencial"
    return None


def raspar():
    """IBM — API de busca do site de carreiras (JSON), filtro Brasil na fonte."""
    print(f"Iniciando scraper da IBM via API {API} (Brazil)")
    jobs, inicio = [], 0
    try:
        while True:
            resp = requests.post(API, json=_corpo(inicio), timeout=TIMEOUT,
                                 headers={**HEADERS, "Content-Type": "application/json", "Accept": "application/json",
                                          "Origin": "https://www.ibm.com", "Referer": "https://www.ibm.com/"})
            resp.raise_for_status()
            hits = resp.json().get("hits") or {}
            lote = hits.get("hits") or []
            jobs.extend(h.get("_source") or {} for h in lote)
            inicio += len(lote)
            if not lote or inicio >= (hits.get("total") or {}).get("value", 0):
                break
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da IBM: {e}")
        return []

    somar_brutas(len(jobs))

    print(f"{len(jobs)} vagas no Brasil. Aplicando filtro...")
    vagas = []
    for job in jobs:
        res = _classificar(job.get("field_keyword_19") or "")
        if not res:
            continue
        localizacao, modelo = res
        job_id = job.get("field_text_01")
        vaga = {
            "empresa": "IBM",
            "titulo": (job.get("title") or "").strip(),
            "localizacao": localizacao,
            "modelo_trabalho": modelo,
            # mesmo formato de URL do scraper antigo
            "url_vaga": f"https://careers.ibm.com/pt_BR/careers/JobDetail?jobId={job_id}&source=WEB_Search_LA",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

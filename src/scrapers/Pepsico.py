# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

import requests

from src.scrapers._ats import somar_brutas, HEADERS, TIMEOUT, eh_rmc, eh_tech, log_vaga

API = "https://www.pepsicojobs.com/api/jobs"


def raspar():
    """PepsiCo (iCIMS/Jibe) — API JSON com filtro Brasil na fonte; região de Campinas + tech."""
    print(f"Iniciando scraper da PepsiCo via API {API} (location=Brazil)")
    jobs, pagina = [], 1
    try:
        while True:
            resp = requests.get(API, params={"location": "Brazil", "limit": 100, "page": pagina},
                                headers=HEADERS, timeout=TIMEOUT)
            resp.raise_for_status()
            dados = resp.json()
            lote = [j.get("data") or {} for j in (dados.get("jobs") or [])]
            jobs.extend(lote)
            if not lote or len(jobs) >= (dados.get("totalCount") or 0):
                break
            pagina += 1
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da PepsiCo: {e}")
        return []

    somar_brutas(len(jobs))

    print(f"{len(jobs)} vagas retornadas. Aplicando filtro...")
    vagas = []
    for job in jobs:
        cidade = (job.get("city") or "").strip()
        pais = (job.get("country") or "").lower()
        if pais not in ("brazil", "brasil", "br") or not eh_rmc(cidade):
            continue
        cats = job.get("category") or []
        if not eh_tech(job.get("title"), " ".join(cats) if isinstance(cats, list) else str(cats)):
            continue
        vaga = {
            "empresa": "PepsiCo",
            "titulo": (job.get("title") or "").strip(),
            "localizacao": cidade,
            "modelo_trabalho": "Não informado",
            "url_vaga": f"https://www.pepsicojobs.com/main/jobs/{job.get('req_id')}?lang=en-us",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

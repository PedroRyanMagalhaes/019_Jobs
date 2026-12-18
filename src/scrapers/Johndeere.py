# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

import requests

from src.scrapers._ats import somar_brutas, HEADERS, TIMEOUT, log_vaga, modelo_trabalho

API = "https://careers.deere.com/api/pcsx/search"


def raspar():
    """John Deere (Eightfold PCSX) — API JSON, filtro Brasil na fonte. Aceita Indaiatuba e Campinas."""
    print(f"Iniciando scraper da John Deere via API {API} (location=Brazil)")
    jobs, start = [], 0
    try:
        while True:
            resp = requests.get(API, params={"domain": "johndeere.com", "query": "", "location": "Brazil",
                                             "start": start, "sort_by": "timestamp", "filter_include_remote": 1},
                                headers=HEADERS, timeout=TIMEOUT)
            resp.raise_for_status()
            dados = resp.json().get("data") or {}
            lote = dados.get("positions") or []
            jobs.extend(lote)
            start += len(lote)
            if not lote or start >= (dados.get("count") or 0):
                break
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da John Deere: {e}")
        return []

    somar_brutas(len(jobs))

    print(f"{len(jobs)} vagas no Brasil. Aplicando filtro...")
    vagas = []
    for job in jobs:
        locais = job.get("locations") or []
        texto = " | ".join(locais).lower()
        if "indaiatuba" not in texto and "campinas" not in texto:
            continue
        vaga = {
            "empresa": "John Deere",
            "titulo": (job.get("name") or "").strip(),
            "localizacao": " / ".join(locais),
            "modelo_trabalho": modelo_trabalho(job.get("workLocationOption"), "Híbrido"),
            "url_vaga": f"https://careers.deere.com/careers/job/{job['id']}",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

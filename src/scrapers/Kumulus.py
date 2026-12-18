# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

import requests

from src.scrapers._ats import somar_brutas, HEADERS, TIMEOUT, modelo_trabalho

API = "https://api.quickin.io/public/careersites/kumulus/jobs"


def raspar():
    """Kumulus (Quickin) — API pública JSON, sem navegador. Aceita vagas em Campinas."""
    print(f"Iniciando scraper da Kumulus em {API}")
    jobs, pagina = [], 1
    try:
        while True:
            resp = requests.get(API, params={"sort": "-created_at", "limit": 50, "page": pagina},
                                headers=HEADERS, timeout=TIMEOUT)
            resp.raise_for_status()
            dados = resp.json()
            jobs.extend(dados.get("docs") or [])
            if pagina >= (dados.get("pages") or 1):
                break
            pagina += 1
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Kumulus: {e}")
        return []

    somar_brutas(len(jobs))

    print(f"{len(jobs)} vagas publicadas no total. Aplicando filtro...")
    vagas = []
    for job in jobs:
        cidade = (job.get("city") or "").strip()
        if "campinas" not in cidade.lower():
            continue
        vaga = {
            "empresa": "Kumulus",
            "titulo": (job.get("title") or "").strip(),
            "localizacao": cidade,
            "modelo_trabalho": modelo_trabalho(job.get("workplace_type"), "Presencial"),
            "url_vaga": f"https://jobs.quickin.io/kumulus/jobs/{job['_id']}",  # mesmo formato do scraper antigo
        }
        vagas.append(vaga)
        print(f"  [VAGA VÁLIDA] {vaga['titulo']} ({vaga['localizacao']}) -> {vaga['modelo_trabalho']}")

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

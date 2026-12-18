# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

import re

import requests

from src.scrapers._ats import somar_brutas, HEADERS, TIMEOUT, log_vaga, slugify

API = "https://api.inhire.app/job-posts/public/pages"


def raspar():
    """
    Venturus (inhire) — API pública (header X-Tenant). Mesma regra do scraper antigo:
    aceita vagas Remotas ou Híbridas em Campinas, lendo o "(Híbrido - Cidade)" do fim do título.
    """
    print(f"Iniciando scraper da Venturus via API {API} (tenant venturus)")
    try:
        resp = requests.get(API, headers={**HEADERS, "Accept": "application/json", "X-Tenant": "venturus"}, timeout=TIMEOUT)
        resp.raise_for_status()
        jobs = resp.json().get("jobsPage") or []
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Venturus: {e}")
        return []

    somar_brutas(len(jobs))

    print(f"{len(jobs)} vagas publicadas no total. Aplicando filtro...")
    vagas = []
    for job in jobs:
        bruto = (job.get("displayName") or "").strip()
        modelo, localizacao, titulo = "Não informado", "Não informado", bruto
        m = re.search(r"\(([^)]+)\)$", bruto)
        if m:
            info = m.group(1)
            titulo = bruto.replace(f"({info})", "").strip()
            if "remoto" in info.lower():
                modelo, localizacao = "Remoto", "Remoto"
            elif "híbrido" in info.lower():
                modelo = "Híbrido"
                partes = info.split("-")
                localizacao = partes[1].strip() if len(partes) > 1 else info
            else:
                localizacao = info

        if not (modelo == "Remoto" or (modelo == "Híbrido" and "campinas" in localizacao.lower())):
            continue

        vaga = {
            "empresa": "Venturus",
            "titulo": titulo,
            "localizacao": localizacao,
            "modelo_trabalho": modelo,
            # mesmo formato de URL do site (/vagas/<id>/<slug-do-titulo>)
            "url_vaga": f"https://venturus.inhire.app/vagas/{job['jobId']}/{slugify(bruto)}",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

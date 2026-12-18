# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

import re

import requests

from src.scrapers._ats import somar_brutas, HEADERS, TIMEOUT, modelo_trabalho

API = "https://api.lever.co/v0/postings/ciandt?mode=json"


def _locais(job):
    cat = job.get("categories") or {}
    return [l for l in ([cat.get("location")] + list(cat.get("allLocations") or [])) if l]


def raspar():
    """
    CI&T — migrou para o Lever (jobs.lever.co/ciandt). API pública JSON, sem navegador.
    Regra (igual à antiga): vagas em Campinas + vagas abertas para o Brasil todo (remotas/híbridas).
    """
    print(f"Iniciando scraper da CI&T em {API}")
    try:
        resp = requests.get(API, headers=HEADERS, timeout=TIMEOUT)
        resp.raise_for_status()
        jobs = resp.json()
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da CI&T: {e}")
        return []

    somar_brutas(len(jobs))

    print(f"{len(jobs)} vagas publicadas no total. Aplicando filtro...")
    vagas = []
    for job in jobs:
        locais = _locais(job)
        texto = " | ".join(locais).lower()
        if "campinas" not in texto and not any(l.strip().lower() in ("brazil", "brasil") for l in locais):
            continue

        # Títulos vêm como "[Job - 32084]Tech Lead ..." ou "[29753] - Senior ..." → remove o prefixo
        titulo = re.sub(r"^\s*\[(?:Job\s*-\s*)?\d+\]\s*-?\s*", "", job.get("text") or "").strip()
        vaga = {
            "empresa": "CI&T",
            "titulo": titulo,
            "localizacao": (job.get("categories") or {}).get("location") or "Brazil",
            "modelo_trabalho": modelo_trabalho(job.get("workplaceType"), "Remoto/Híbrido"),
            "url_vaga": job.get("hostedUrl"),
        }
        vagas.append(vaga)
        print(f"  [VAGA VÁLIDA] {vaga['titulo']} ({vaga['localizacao']}) -> {vaga['modelo_trabalho']}")

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

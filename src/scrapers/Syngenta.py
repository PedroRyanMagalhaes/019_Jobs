# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, eh_tech, log_vaga, smartrecruiters_slug, smartrecruiters_vagas


def raspar():
    """Syngenta (SmartRecruiters 'SyngentaGroup') — Brasil na fonte; região de Campinas + termo/área de tech."""
    print("Iniciando scraper da Syngenta via API SmartRecruiters (SyngentaGroup, br)")
    try:
        jobs = smartrecruiters_vagas("SyngentaGroup", country="br")
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Syngenta: {e}")
        return []

    print(f"{len(jobs)} vagas no Brasil. Aplicando filtro...")
    vagas = []
    for job in jobs:
        loc = job.get("location") or {}
        cidade = loc.get("city") or ""
        if not eh_rmc(cidade) or not eh_tech(job.get("name"), (job.get("department") or {}).get("label")):
            continue
        vaga = {
            "empresa": "Syngenta",
            "titulo": (job.get("name") or "").strip(),
            "localizacao": cidade,
            "modelo_trabalho": "Remoto" if loc.get("remote") else ("Híbrido" if loc.get("hybrid") else "Presencial"),
            "url_vaga": f"https://jobs.smartrecruiters.com/SyngentaGroup/{job['id']}-{smartrecruiters_slug(job['name'])}",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

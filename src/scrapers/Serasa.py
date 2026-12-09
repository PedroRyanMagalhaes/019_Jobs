# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, eh_tech, log_vaga, smartrecruiters_slug, smartrecruiters_vagas

# Áreas de tecnologia do SmartRecruiters da Experian
AREAS_TECH = {"technology", "data management", "product development", "data science & analytics",
              "information technology", "engineering"}


def raspar():
    """
    Serasa Experian (SmartRecruiters 'Experian') — Brasil na fonte.
    Aceita: região de Campinas (qualquer área tech) ou vagas REMOTAS de áreas de tecnologia.
    """
    print("Iniciando scraper da Serasa Experian via API SmartRecruiters (Experian, br)")
    try:
        jobs = smartrecruiters_vagas("Experian", country="br")
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Serasa Experian: {e}")
        return []

    print(f"{len(jobs)} vagas no Brasil. Aplicando filtro...")
    vagas = []
    for job in jobs:
        loc = job.get("location") or {}
        cidade = loc.get("city") or ""
        area = ((job.get("department") or {}).get("label") or "").strip()
        area_tech = area.lower() in AREAS_TECH
        if not ((eh_rmc(cidade) and (area_tech or eh_tech(job.get("name")))) or (loc.get("remote") and area_tech)):
            continue
        vaga = {
            "empresa": "Serasa Experian",
            "titulo": (job.get("name") or "").strip(),
            "localizacao": "Remoto (Brasil)" if loc.get("remote") else cidade,
            "modelo_trabalho": "Remoto" if loc.get("remote") else ("Híbrido" if loc.get("hybrid") else "Presencial"),
            "url_vaga": f"https://jobs.smartrecruiters.com/Experian/{job['id']}-{smartrecruiters_slug(job['name'])}",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

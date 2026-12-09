# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import log_vaga, smartrecruiters_slug, smartrecruiters_vagas

# trid fixo: mantém o mesmo formato de URL que o scraper antigo salvava (deduplicação)
TRID = "db56bb2e-8a0c-4faa-9b8d-298f76b85aae"


def raspar():
    """Bosch (SmartRecruiters) — API pública, filtro Brasil + Campinas na fonte. Modelo: Híbrido (regra do projeto)."""
    print("Iniciando scraper da Bosch via API SmartRecruiters (BoschGroup, br, Campinas)")
    try:
        jobs = smartrecruiters_vagas("BoschGroup", country="br", city="Campinas")
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Bosch: {e}")
        return []

    vagas = []
    for job in jobs:
        vaga = {
            "empresa": "Bosch",
            "titulo": (job.get("name") or "").strip(),
            "localizacao": (job.get("location") or {}).get("city") or "Campinas",
            "modelo_trabalho": "Híbrido",
            "url_vaga": f"https://jobs.smartrecruiters.com/BoschGroup/{job['id']}-{smartrecruiters_slug(job['name'])}?trid={TRID}",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

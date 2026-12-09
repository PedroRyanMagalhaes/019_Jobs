# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, eh_tech, log_vaga, modelo_trabalho, successfactors_csb_vagas

BASE = "https://basf.jobs/red_SA"


def raspar():
    """BASF (SuccessFactors CSB, site América do Sul) — Brasil na fonte; região de Campinas + tech."""
    print(f"Iniciando scraper da BASF via API SuccessFactors ({BASE}, Brasil)")
    try:
        jobs = successfactors_csb_vagas(BASE, locale="pt_BR", facet_filters={"jobLocationCountry": ["Brasil"]})
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da BASF: {e}")
        return []

    print(f"{len(jobs)} vagas no Brasil. Aplicando filtro...")
    vagas = []
    for job in jobs:
        titulo = (job.get("unifiedStandardTitle") or "").strip()
        locais = [l.strip() for l in (job.get("jobLocationShort") or []) if l and l.strip()]
        rmc = [l for l in locais if eh_rmc(l)]
        if not rmc or "banco de talentos" in titulo.lower() or not eh_tech(titulo):
            continue
        flex = job.get("custWorkFlexibility")
        vaga = {
            "empresa": "BASF",
            "titulo": titulo,
            "localizacao": " / ".join(rmc),
            "modelo_trabalho": modelo_trabalho(flex[0] if isinstance(flex, list) and flex else flex, "Não informado"),
            "url_vaga": f"{BASE}/job/{job.get('urlTitle')}/{job.get('id')}/",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, eh_tech, log_vaga, successfactors_csb_vagas

BASE = "https://jobs.tetrapak.com"


def raspar():
    """
    Tetra Pak (SuccessFactors CSB) — Brasil na fonte; região de Campinas (fábrica de Monte Mor) + tech.
    ⚠️ Este site só responde com locale en_GB (pt_BR/en_US devolvem 0).
    """
    print(f"Iniciando scraper da Tetra Pak via API SuccessFactors ({BASE}, Brazil)")
    try:
        jobs = successfactors_csb_vagas(BASE, locale="en_GB", facet_filters={"jobLocationCountry": ["Brazil"]})
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Tetra Pak: {e}")
        return []

    print(f"{len(jobs)} vagas no Brasil. Aplicando filtro...")
    vagas = []
    for job in jobs:
        titulo = (job.get("unifiedStandardTitle") or "").strip()
        rmc = [l.strip() for l in (job.get("jobLocationShort") or []) if l and eh_rmc(l)]
        if not rmc or "talent pool" in titulo.lower() or not eh_tech(titulo):
            continue
        vaga = {
            "empresa": "Tetra Pak",
            "titulo": titulo,
            "localizacao": " / ".join(rmc),
            "modelo_trabalho": "Não informado",
            "url_vaga": f"{BASE}/job/{job.get('urlTitle')}/{job.get('id')}-en_GB/",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

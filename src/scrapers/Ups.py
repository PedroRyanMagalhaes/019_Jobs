# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, eh_tech, log_vaga, phenom_vagas, slugify

BASE = "https://www.jobs-ups.com/ccsa/pt"  # site UPS América Latina (Phenom)


def raspar():
    """UPS (Phenom, site ccsa/pt) — busca "Brazil" via API /widgets; região de Campinas + tech (a maioria é Itajaí/SP)."""
    print(f"Iniciando scraper da UPS via API Phenom ({BASE}, keywords=Brazil)")
    try:
        jobs = phenom_vagas(BASE, "Brazil", lang="pt_ccsa", country="ccsa")
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da UPS: {e}")
        return []

    print(f"{len(jobs)} vagas retornadas. Aplicando filtro...")
    vagas, vistas = [], set()
    for job in jobs:
        cidade = (job.get("city") or "").strip()
        titulo = (job.get("title") or "").strip()
        if job.get("jobSeqNo") in vistas or not eh_rmc(cidade) or not eh_tech(titulo, job.get("category")):
            continue
        vistas.add(job.get("jobSeqNo"))
        vaga = {
            "empresa": "UPS",
            "titulo": titulo,
            "localizacao": cidade.title(),
            "modelo_trabalho": "Não informado",
            "url_vaga": f"{BASE}/job/{job['jobSeqNo']}/{slugify(titulo)}",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

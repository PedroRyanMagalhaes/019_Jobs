# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, eh_tech, log_vaga, phenom_vagas, slugify

BASE = "https://careers.merckgroup.com/global/en"


def _eh_ti(job):
    return (job.get("category") or "").strip().upper() == "IT" or eh_tech(job.get("title"))


def raspar():
    """
    Merck (Phenom People) — buscas "Campinas" e "Brazil" via API /widgets; região de Campinas + vagas de TI.
    A busca "Brazil" garante que o site devolve algo quando não há vaga em Campinas (senão o alerta dispara à toa).
    """
    print(f"Iniciando scraper da Merck via API Phenom ({BASE}, keywords=Campinas/Brazil)")
    try:
        jobs = phenom_vagas(BASE, "Campinas", lang="en_global") + phenom_vagas(BASE, "Brazil", lang="en_global")
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Merck: {e}")
        return []

    print(f"{len(jobs)} vagas retornadas. Aplicando filtro...")
    vagas, vistas = [], set()
    for job in jobs:
        cidade = (job.get("city") or "").strip()
        if not eh_rmc(cidade) or not _eh_ti(job) or job.get("jobSeqNo") in vistas:
            continue
        vistas.add(job.get("jobSeqNo"))
        titulo = (job.get("title") or "").strip()
        vaga = {
            "empresa": "Merck",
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

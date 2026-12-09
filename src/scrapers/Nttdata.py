# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, log_vaga, phenom_vagas, slugify

BASE = "https://careers.nttdata.com/global/en"


def raspar():
    """
    NTT Data (Phenom, consultoria de TI) — busca "Brazil" via API /widgets.
    Aceita região de Campinas ou vagas do Brasil sem cidade / marcadas como remotas (todas tech).
    """
    print(f"Iniciando scraper da NTT Data via API Phenom ({BASE}, keywords=Brazil)")
    try:
        jobs = phenom_vagas(BASE, "Brazil")
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da NTT Data: {e}")
        return []

    print(f"{len(jobs)} vagas retornadas. Aplicando filtro...")
    vagas, vistas = [], set()
    for job in jobs:
        if (job.get("country") or "").lower() not in ("brazil", "brasil") or job.get("jobSeqNo") in vistas:
            continue
        titulo = (job.get("title") or "").strip()
        if "banco de talentos" in titulo.lower():
            continue
        cidade = (job.get("city") or "").strip()
        remoto = "remot" in (job.get("remoteType") or "").lower() or not cidade
        if not (eh_rmc(cidade) or remoto):
            continue
        vistas.add(job.get("jobSeqNo"))
        vaga = {
            "empresa": "NTT Data",
            "titulo": titulo,
            "localizacao": cidade if cidade else "Brasil (Remoto)",
            "modelo_trabalho": "Remoto" if remoto else "Não informado",
            "url_vaga": f"{BASE}/job/{job['jobSeqNo']}/{slugify(titulo)}",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

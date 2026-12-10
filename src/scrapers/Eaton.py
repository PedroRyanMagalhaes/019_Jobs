# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_banco_talentos, eh_regiao, eh_tech, eightfold_vagas, log_vaga, modelo_trabalho


def raspar():
    """Eaton (centro de engenharia em Valinhos) — Eightfold (jobs.eaton.com), Brasil na fonte. Só vagas de TI/engenharia de software."""
    print("Iniciando scraper da Eaton via API Eightfold (eaton.eightfold.ai, Brazil)")
    try:
        jobs = eightfold_vagas("eaton.eightfold.ai", "eaton.com", "Brazil")
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Eaton: {e}")
        return []

    print(f"{len(jobs)} vagas retornadas. Aplicando filtro...")
    vagas = []
    for job in jobs:
        titulo = (job.get("name") or "").strip()
        locais = [l for l in (job.get("locations") or []) if "BR" in l or "Brazil" in l or "Brasil" in l]
        local = " / ".join(locais)
        modelo = modelo_trabalho(job.get("workLocationOption"), "Presencial")
        if not locais or eh_banco_talentos(titulo):
            continue
        if not (eh_regiao(local) or modelo == "Remoto"):
            continue
        if not eh_tech(titulo, job.get("department")):
            continue
        vaga = {
            "empresa": "Eaton",
            "titulo": titulo,
            "localizacao": local,
            "modelo_trabalho": modelo,
            "url_vaga": f"https://eaton.eightfold.ai/careers/job/{job['id']}",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

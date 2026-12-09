# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import greenhouse_vagas, log_vaga


def raspar():
    """Enforce (Greenhouse) — API pública. Aceita vagas com 'Campinas' no local (inclui 'São Paulo ou Campinas')."""
    print("Iniciando scraper da Enforce via API Greenhouse (board 'enforce')")
    try:
        jobs = greenhouse_vagas("enforce")
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Enforce: {e}")
        return []

    print(f"{len(jobs)} vagas publicadas no total. Aplicando filtro...")
    vagas = []
    for job in jobs:
        local = ((job.get("location") or {}).get("name") or "").strip()
        if "campinas" not in local.lower():
            continue
        vaga = {
            "empresa": "Enforce",
            "titulo": (job.get("title") or "").strip(),
            "localizacao": local,
            "modelo_trabalho": "Presencial",
            "url_vaga": f"https://job-boards.greenhouse.io/enforce/jobs/{job['id']}",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

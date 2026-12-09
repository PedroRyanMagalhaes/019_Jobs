# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, greenhouse_vagas, log_vaga


def raspar():
    """
    Agibank (Greenhouse 'agibank', sede em Campinas) — API pública.
    Aceita TODAS as vagas da região de Campinas (decisão: o funil/Gemini decide tech x non-tech, uma vez por vaga).
    """
    print("Iniciando scraper do Agibank via API Greenhouse (board 'agibank')")
    try:
        jobs = greenhouse_vagas("agibank")
    except Exception as e:
        print(f"❌ Erro ao buscar vagas do Agibank: {e}")
        return []

    print(f"{len(jobs)} vagas publicadas no total. Aplicando filtro...")
    vagas = []
    for job in jobs:
        local = ((job.get("location") or {}).get("name") or "").strip()
        # vagas "nacionais" listam várias UFs separadas por ';' — só entra se for da RMC
        if ";" in local or not eh_rmc(local):
            continue
        vaga = {
            "empresa": "Agibank",
            "titulo": (job.get("title") or "").strip(),
            "localizacao": local,
            "modelo_trabalho": "Não informado",
            "url_vaga": job.get("absolute_url") or f"https://job-boards.greenhouse.io/agibank/jobs/{job['id']}",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

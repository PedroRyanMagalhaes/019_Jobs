# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_banco_talentos, eh_regiao, inhire_vagas, log_vaga, modelo_trabalho, slugify


def raspar():
    """Matera (fintech, sede em Campinas) — inhire 'matera', API pública. Empresa de tech: região estendida + remotas."""
    print("Iniciando scraper da Matera via API inhire (tenant matera)")
    try:
        jobs = inhire_vagas("matera")
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Matera: {e}")
        return []

    print(f"{len(jobs)} vagas publicadas no total. Aplicando filtro...")
    vagas = []
    for job in jobs:
        titulo = (job.get("displayName") or "").strip()
        local = job.get("location") or ""
        modelo = modelo_trabalho(job.get("workplaceType"))
        if eh_banco_talentos(titulo) or not (eh_regiao(local) or modelo == "Remoto"):
            continue
        vaga = {
            "empresa": "Matera",
            "titulo": titulo,
            "localizacao": "Remoto (Brasil)" if modelo == "Remoto" else local,
            "modelo_trabalho": modelo,
            "url_vaga": f"https://matera.inhire.app/vagas/{job['jobId']}/{slugify(titulo)}",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

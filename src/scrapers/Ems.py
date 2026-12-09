# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, eh_tech, izirh_vagas, log_vaga, modelo_trabalho

SUBDOMINIO = "gruponc.izirh.io"


def raspar():
    """Grupo EMS (izirh) — API JSON; região de Campinas (Hortolândia) + vagas de tech."""
    print(f"Iniciando scraper da EMS via API izirh ({SUBDOMINIO})")
    try:
        jobs = izirh_vagas(SUBDOMINIO)
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da EMS: {e}")
        return []

    print(f"{len(jobs)} vagas publicadas. Aplicando filtro...")
    vagas = []
    for job in jobs:
        cidade = (job.get("city") or "").strip()
        titulo = (job.get("name") or "").strip()
        if not eh_rmc(cidade) or not eh_tech(titulo):
            continue
        uf = (job.get("state") or "").strip()
        vaga = {
            "empresa": "EMS",
            "titulo": titulo,
            "localizacao": f"{cidade} - {uf}" if uf else cidade,
            "modelo_trabalho": modelo_trabalho((job.get("workModel") or {}).get("name"), "Não informado"),
            "url_vaga": f"https://{SUBDOMINIO}/vagas/{job['id']}",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

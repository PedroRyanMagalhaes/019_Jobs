# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import (_workday_locais, eh_banco_talentos, eh_regiao, eh_tech, log_vaga, modelo_trabalho,
                               workday_facetas, workday_vagas)

import re

HOST, TENANT, SITE = "thomsonreuters.wd5.myworkdayjobs.com", "thomsonreuters", "External_Career_Site"
# Em Campinas a TR tem time de suporte do software Domínio: o eh_tech não pega "Analista de Suporte",
# então suporte NA REGIÃO vai para o funil e o Gemini decide (remoto fora da região, não).
SUPORTE = re.compile(r"\bsuporte\b", re.I)


def raspar():
    """
    Thomson Reuters (escritório de Campinas) — Workday, Brasil na fonte. A listagem não traz o local,
    então cada vaga do Brasil é detalhada. Só vagas de TI (suporte de software entra; o Gemini decide no funil).
    """
    print(f"Iniciando scraper Workday da Thomson Reuters em https://{HOST}/en-US/{SITE} (via API)")
    try:
        jobs = workday_vagas(HOST, TENANT, SITE, workday_facetas(HOST, TENANT, SITE, {"Brazil"}))
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Thomson Reuters: {e}")
        return []

    print(f"{len(jobs)} vagas no Brasil. Conferindo local...")
    vagas = []
    for job in jobs:
        titulo = (job.get("title") or "").strip()
        if eh_banco_talentos(titulo) or not (eh_tech(titulo) or SUPORTE.search(titulo)):
            continue
        local = job.get("locationsText") or _workday_locais(HOST, TENANT, SITE, job) or ""
        modelo = modelo_trabalho(job.get("remoteType"), "Presencial")
        na_regiao = eh_regiao(local + " " + titulo)
        if not (na_regiao or modelo == "Remoto"):
            continue
        if not eh_tech(titulo) and not na_regiao:
            continue
        vaga = {
            "empresa": "Thomson Reuters",
            "titulo": titulo,
            "localizacao": local or "Brasil",
            "modelo_trabalho": modelo,
            "url_vaga": f"https://{HOST}/en-US/{SITE}{job.get('externalPath', '')}",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

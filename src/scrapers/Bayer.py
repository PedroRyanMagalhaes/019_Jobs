# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, eh_tech, raspar_workday


def raspar():
    """
    Bayer (Workday) — Brasil na fonte (~10 vagas); região de Campinas + termo de tech filtrados aqui.
    Antes filtrava a família "Information Technology" na fonte, mas aí "0 vagas de TI no Brasil" parecia
    scraper quebrado e disparava o alerta.
    """
    return raspar_workday(
        empresa="Bayer",
        host="bayer.wd103.myworkdayjobs.com", tenant="bayer", site="Bayer_External_Career_Site", idioma="en-US",
        filtros_por_nome={"Brazil"},
        aceitar=lambda job: eh_rmc(job.get("locationsText")) and eh_tech(job.get("title")),
    )


if __name__ == "__main__":
    print(len(raspar()))

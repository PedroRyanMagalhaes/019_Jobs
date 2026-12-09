# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, eh_tech, raspar_workday


def raspar():
    """FedEx (Workday, site América Latina) — Brasil na fonte; região de Campinas (Viracopos) + tech."""
    return raspar_workday(
        empresa="FedEx",
        host="fedex.wd1.myworkdayjobs.com", tenant="fedex", site="FXE-LAC_External_Career_Site", idioma="en-US",
        filtros_por_nome={"Brazil"},
        aceitar=lambda job: eh_rmc(job.get("locationsText")) and eh_tech(job.get("title")),
    )


if __name__ == "__main__":
    print(len(raspar()))

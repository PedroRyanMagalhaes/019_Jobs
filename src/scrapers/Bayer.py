# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, raspar_workday


def raspar():
    """Bayer (Workday) — Brasil + família "Information Technology" filtrados na fonte; região de Campinas."""
    return raspar_workday(
        empresa="Bayer",
        host="bayer.wd103.myworkdayjobs.com", tenant="bayer", site="Bayer_External_Career_Site", idioma="en-US",
        filtros_por_nome={"Brazil", "Information Technology"},
        aceitar=lambda job: eh_rmc(job.get("locationsText")),
    )


if __name__ == "__main__":
    print(len(raspar()))

# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import raspar_workday


def raspar():
    """Cadence (Workday) — só o escritório de Campinas ("CAMPINAS 01"), filtrado na fonte. 100% engenharia."""
    return raspar_workday(
        empresa="Cadence",
        host="cadence.wd1.myworkdayjobs.com", tenant="cadence", site="External_Careers", idioma="en-US",
        filtros_por_nome={"CAMPINAS 01"},
        aceitar=lambda job: True,
    )


if __name__ == "__main__":
    print(len(raspar()))

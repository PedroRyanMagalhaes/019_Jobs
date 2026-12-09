# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import raspar_workday


def raspar():
    """Goodyear (Workday) — planta de Americana filtrada na fonte. Modelo sempre Híbrido (regra do projeto)."""
    return raspar_workday(
        empresa="Goodyear",
        host="goodyear.wd1.myworkdayjobs.com", tenant="goodyear", site="GoodyearCareers", idioma="pt-BR",
        filtros_por_nome={"BR Americana Plt"},
        aceitar=lambda job: True,
        modelo_padrao="Híbrido",
        query_url="locations=8e6033e1c034100168b54cd8fd530000",
    )


if __name__ == "__main__":
    print(len(raspar()))

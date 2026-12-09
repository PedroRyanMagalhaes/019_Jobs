# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import raspar_workday


def raspar():
    """Toyota (Workday) — unidades de Indaiatuba e Sorocaba, filtradas na fonte. Modelo sempre Híbrido (regra do projeto)."""
    return raspar_workday(
        empresa="Toyota",
        host="toyota.wd503.myworkdayjobs.com", tenant="toyota", site="TLAC", idioma="pt-BR",
        filtros_por_nome={"Indaiatuba", "Sorocaba"},
        aceitar=lambda job: True,
        modelo_padrao="Híbrido",
        query_url="locations=1653f1f75d68011123afd9c942017f55&locations=1653f1f75d680169d1ecbdc6da00593a",
    )


if __name__ == "__main__":
    print(len(raspar()))

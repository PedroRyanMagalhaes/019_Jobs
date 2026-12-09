# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import raspar_workday


def raspar():
    """Samsung (Workday) — filtra Brasil na fonte e aceita só Campinas (SRBR)."""
    return raspar_workday(
        empresa="Samsung",
        host="sec.wd3.myworkdayjobs.com", tenant="sec", site="Samsung_Careers", idioma="pt-BR",
        filtros_por_nome={"Brazil"},
        aceitar=lambda job: "campinas" in (job.get("locationsText") or "").lower(),
        query_url="Location_Country=1a29bb1357b240ab99a2fa755cc87c0e",
    )


if __name__ == "__main__":
    print(len(raspar()))

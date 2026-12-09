# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import raspar_workday


def raspar():
    """3M (Workday) — filtra Brasil na fonte e aceita só Sumaré."""
    return raspar_workday(
        empresa="3M",
        host="3m.wd1.myworkdayjobs.com", tenant="3m", site="Search", idioma="pt-BR",
        filtros_por_nome={"Brazil"},
        aceitar=lambda job: any(c in (job.get("locationsText") or "").lower() for c in ("sumare", "sumaré")),
        query_url="Location_Country=1a29bb1357b240ab99a2fa755cc87c0e",
        modelo_se_ausente="Híbrido",
    )


if __name__ == "__main__":
    print(len(raspar()))

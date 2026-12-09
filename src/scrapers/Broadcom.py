# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import raspar_workday


def raspar():
    """Broadcom (Workday) — no Brasil só publica remoto: local "Brazil-Remote Location", filtrado na fonte."""
    return raspar_workday(
        empresa="Broadcom",
        host="broadcom.wd1.myworkdayjobs.com", tenant="broadcom", site="External_Career", idioma="en-US",
        filtros_por_nome={"Brazil-Remote Location"},
        aceitar=lambda job: True,
        modelo_padrao="Remoto",
    )


if __name__ == "__main__":
    print(len(raspar()))

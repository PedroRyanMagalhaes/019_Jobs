# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_regiao, eh_tech, raspar_workday


def _aceitar(job):
    local, titulo = job.get("locationsText") or "", job.get("title") or ""
    return (eh_regiao(local) or "remote" in local.lower()) and eh_tech(titulo)


def raspar():
    """Flex (Sorocaba/Jaguariúna) — Workday 'flextronics', Brasil na fonte. Manufatura: só vagas de TI. Hoje o Brasil só tem Manaus."""
    return raspar_workday(
        empresa="Flex",
        host="flextronics.wd1.myworkdayjobs.com", tenant="flextronics", site="Careers", idioma="en-US",
        filtros_por_nome={"Brazil"},
        aceitar=_aceitar,
    )


if __name__ == "__main__":
    print(len(raspar()))

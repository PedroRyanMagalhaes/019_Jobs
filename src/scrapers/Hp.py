# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, raspar_workday


def _aceitar(job):
    local = job.get("locationsText") or ""
    return eh_rmc(local) or job.get("remoteType") == "Remote" or "remote" in local.lower()


def raspar():
    """HP Inc. (Workday) — filtro Brasil na fonte; aceita região de Campinas e vagas remotas."""
    return raspar_workday(
        empresa="HP",
        host="hp.wd5.myworkdayjobs.com", tenant="hp", site="ExternalCareerSite", idioma="en-US",
        filtros_por_nome={"Brazil"},
        aceitar=_aceitar,
    )


if __name__ == "__main__":
    print(len(raspar()))

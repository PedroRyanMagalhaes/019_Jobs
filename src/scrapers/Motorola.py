# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import raspar_workday


def _local(job):
    return (job.get("locationsText") or "").lower()


def _aceitar(job):
    # Vagas remotas no Brasil ("Brazil Remote Work"/"Brazil Offsite") ou em Campinas
    local = _local(job)
    return "brazil remote work" in local or "brazil offsite" in local or "campinas" in local


def _modelo(job):
    # "Brazil Remote Work"/"Offsite" é sempre remoto; Campinas usa o remoteType da vaga
    local = _local(job)
    return "Remoto" if ("remote work" in local or "offsite" in local) else None


def raspar():
    """Motorola Solutions (Workday) — filtra Brasil na fonte."""
    return raspar_workday(
        empresa="Motorola",
        host="motorolasolutions.wd5.myworkdayjobs.com", tenant="motorolasolutions", site="Careers", idioma="en-US",
        filtros_por_nome={"Brazil"},
        aceitar=_aceitar,
        modelo_padrao=_modelo,
        query_url="timeType=d6565dafd0ce4473932b0ce1ce9a0307",
    )


if __name__ == "__main__":
    print(len(raspar()))

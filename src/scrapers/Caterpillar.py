# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

import re

from src.scrapers._ats import eh_regiao, eh_tech, raspar_workday

# Na Caterpillar, "Business Insights Analyst" é a vaga de dados/BI (o eh_tech não pega "insights")
TERMOS_DADOS = re.compile(r"\binsights?\b|analytics", re.I)


def _aceitar(job):
    local, titulo = job.get("locationsText") or "", job.get("title") or ""
    return (eh_regiao(local) or "remote" in local.lower()) and (eh_tech(titulo) or bool(TERMOS_DADOS.search(titulo)))


def raspar():
    """Caterpillar (fábrica em Piracicaba) — Workday, Brasil na fonte. Empresa não-tech: só vagas de TI/dados."""
    return raspar_workday(
        empresa="Caterpillar",
        host="cat.wd5.myworkdayjobs.com", tenant="cat", site="CaterpillarCareers", idioma="en-US",
        filtros_por_nome={"Brazil"},
        aceitar=_aceitar,
    )


if __name__ == "__main__":
    print(len(raspar()))

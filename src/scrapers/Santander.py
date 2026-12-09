# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, raspar_workday

# Famílias de cargo de TI do Workday do Santander — filtro de área NA FONTE
FAMILIAS_TI = {
    "Software Engineering", "Data Analytics & Models", "Technology Risk & Cybersecurity",
    "Product & IT Project Management", "Systems Infrastructure & Communication Platforms",
    "Service & Delivery Management", "Incidents & Problems Management",
    "Data Management & Governance", "Solution Application, Infrastructure & Data Architecture",
}


def raspar():
    """Santander (Workday) — Brasil + famílias de TI filtrados na fonte; aceita só a região de Campinas."""
    return raspar_workday(
        empresa="Santander",
        host="santander.wd3.myworkdayjobs.com", tenant="santander", site="SantanderCareers", idioma="pt-BR",
        filtros_por_nome={"Brazil"} | FAMILIAS_TI,
        aceitar=lambda job: eh_rmc(job.get("locationsText")),
    )


if __name__ == "__main__":
    print(len(raspar()))

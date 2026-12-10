# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_tech, raspar_workday

# Facetas de local da PwC Brasil na região (nomes exatos do Workday; as que não existirem são ignoradas)
LOCAIS = {"AB - Campinas", "Campinas", "Piracicaba", "Sorocaba", "Jundiaí", "Jundiai"}


def raspar():
    """PwC (escritórios de Campinas e Piracicaba) — Workday, local na fonte. Consultoria/auditoria: só vagas de TI."""
    return raspar_workday(
        empresa="PwC",
        host="pwc.wd3.myworkdayjobs.com", tenant="pwc", site="Global_Experienced_Careers", idioma="pt-BR",
        filtros_por_nome=LOCAIS,
        aceitar=lambda job: eh_tech(job.get("title")),
    )


if __name__ == "__main__":
    print(len(raspar()))

# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, gupy_cidade, gupy_tipo, raspar_gupy


def _aceitar(job):
    if "banco de talentos" in (job.get("title") or "").lower():
        return False
    cidade = gupy_cidade(job)
    return eh_rmc(cidade) or (not cidade and gupy_tipo(job) == "remote")


def raspar():
    """Icaro Tech (Gupy, empresa de tech) — vagas na região de Campinas + remotas. JSON embutido, sem navegador."""
    return raspar_gupy("Icaro Tech", "icarotech", _aceitar)


if __name__ == "__main__":
    print(len(raspar()))

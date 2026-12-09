# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, eh_tech, gupy_cidade, raspar_gupy


def _aceitar(job):
    titulo = (job.get("title") or "").lower()
    if "banco de talentos" in titulo:
        return False
    return eh_rmc(gupy_cidade(job)) and eh_tech(job.get("title"), job.get("department"))


def raspar():
    """Mercedes-Benz Cars Brasil (Gupy 'mercedes-benz_cars') — região de Campinas + tech, sem banco de talentos."""
    return raspar_gupy("Mercedes-Benz", "mercedes-benz_cars", _aceitar)


if __name__ == "__main__":
    print(len(raspar()))

# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, gupy_cidade, gupy_tipo, raspar_gupy


def _aceitar(job):
    titulo = (job.get("title") or "").lower()
    if "banco de talentos" in titulo or "radar de talentos" in titulo:
        return False
    cidade = gupy_cidade(job)
    return eh_rmc(cidade) or (not cidade and gupy_tipo(job) == "remote")


def raspar():
    """Sofist (Gupy 'vemprasofist', empresa de tech/QA) — região de Campinas + remotas."""
    return raspar_gupy("Sofist", "vemprasofist", _aceitar)


if __name__ == "__main__":
    print(len(raspar()))

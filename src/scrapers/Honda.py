# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import raspar_gupy, gupy_cidade


def raspar():
    """Honda (Gupy) — vagas em Sumaré. Lê o JSON embutido da página (sem navegador)."""
    return raspar_gupy("Honda", "honda", lambda job: gupy_cidade(job).lower() in ("sumaré", "sumare"))


if __name__ == "__main__":
    print(len(raspar()))

# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import raspar_gupy, gupy_cidade

CIDADES = ("campinas", "jaguariúna", "jaguariuna")


def raspar():
    """Ambev Tech (Gupy) — vagas em Campinas e Jaguariúna. Lê o JSON embutido da página (sem navegador)."""
    return raspar_gupy("Ambev Tech", "ambevtech", lambda job: gupy_cidade(job).lower() in CIDADES)


if __name__ == "__main__":
    print(len(raspar()))

# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import raspar_gupy, regra_gupy


def raspar():
    """Padtec (Gupy 'padtec', comunicações ópticas, sede em Campinas) — região de Campinas estendida + remotas, qualquer área (empresa de tecnologia), sem banco de talentos."""
    return raspar_gupy("Padtec", "padtec", regra_gupy(empresa_tech=True))


if __name__ == "__main__":
    print(len(raspar()))

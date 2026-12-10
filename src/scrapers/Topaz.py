# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import raspar_gupy, regra_gupy


def raspar():
    """Topaz (Gupy 'topazbrasil', software bancário, escritório em Indaiatuba) — região de Campinas estendida + remotas, qualquer área (empresa de tecnologia), sem banco de talentos."""
    return raspar_gupy("Topaz", "topazbrasil", regra_gupy(empresa_tech=True))


if __name__ == "__main__":
    print(len(raspar()))

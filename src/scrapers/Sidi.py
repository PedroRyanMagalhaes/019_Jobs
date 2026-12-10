# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import raspar_gupy, regra_gupy


def raspar():
    """SiDi (Gupy 'sidi', instituto de P&D em Campinas) — região de Campinas estendida + remotas, qualquer área (empresa de tecnologia), sem banco de talentos."""
    return raspar_gupy("SiDi", "sidi", regra_gupy(empresa_tech=True))


if __name__ == "__main__":
    print(len(raspar()))

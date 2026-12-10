# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import raspar_gupy, regra_gupy


def raspar():
    """Michelin Connected Fleet (Gupy 'michelinconnectedfleet', telemetria de frotas, Campinas) — região de Campinas estendida + remotas, só vagas de TI (eh_tech), sem banco de talentos."""
    return raspar_gupy("Michelin Connected Fleet", "michelinconnectedfleet", regra_gupy(empresa_tech=False))


if __name__ == "__main__":
    print(len(raspar()))

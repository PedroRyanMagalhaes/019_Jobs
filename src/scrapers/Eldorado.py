# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import raspar_gupy, gupy_cidade, gupy_tipo


def _aceitar(job):
    # 1. Qualquer vaga em Campinas (presencial, híbrida ou remota)
    # 2. Vagas 100% remotas sem cidade definida (antigo "Remote Work")
    cidade = gupy_cidade(job).lower()
    return "campinas" in cidade or (not cidade and gupy_tipo(job) == "remote")


def raspar():
    """Instituto Eldorado (Gupy). Lê o JSON embutido da página (sem navegador)."""
    return raspar_gupy("Eldorado", "institutoeldorado", _aceitar)


if __name__ == "__main__":
    print(len(raspar()))

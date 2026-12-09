# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, eh_tech, gupy_cidade, raspar_gupy


def _aceitar(job):
    # Empresa grande não-tech: só vagas da região com termo de tecnologia no título/área
    # (não manda vaga de fábrica/vendas para o funil/Gemini)
    return eh_rmc(gupy_cidade(job)) and eh_tech(job.get("title"), job.get("department"))


def raspar():
    """Itaú Unibanco (Gupy) — vagas de tech na região de Campinas. JSON embutido, sem navegador."""
    return raspar_gupy("Itaú Unibanco", "vemproitau", _aceitar)


if __name__ == "__main__":
    print(len(raspar()))

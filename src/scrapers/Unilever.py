# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, eh_tech, log_vaga, radancy_vagas

BASE = "https://careers.unilever.com"
TERMOS = ["Campinas", "Valinhos", "Indaiatuba", "Vinhedo"]  # cidades da RMC com operação Unilever


def raspar():
    """Unilever (Radancy, HTML server-side) — busca por cidade da RMC; mantém só local RMC + tech."""
    print(f"Iniciando scraper da Unilever em {BASE}/search-jobs (HTML via requests)")
    vagas, vistas = [], set()
    try:
        for termo in TERMOS:
            for titulo, local, url in radancy_vagas(BASE, termo, max_paginas=2):
                if url in vistas or not eh_rmc(local) or not eh_tech(titulo):
                    continue
                vistas.add(url)
                vaga = {"empresa": "Unilever", "titulo": titulo, "localizacao": local,
                        "modelo_trabalho": "Não informado", "url_vaga": url}
                vagas.append(vaga)
                log_vaga(vaga)
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Unilever: {e}")
        return []

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

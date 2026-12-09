# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, log_vaga, radancy_vagas

BASE = "https://careers.synopsys.com"


def raspar():
    """Synopsys (Radancy, HTML server-side) — busca "Brazil"; aceita região de Campinas ou remoto no Brasil."""
    print(f"Iniciando scraper da Synopsys em {BASE}/search-jobs/Brazil (HTML via requests)")
    vagas, vistas = [], set()
    try:
        for titulo, local, url in radancy_vagas(BASE, "Brazil", max_paginas=2):
            l = local.lower()
            remoto_br = "brazil" in l and "remote" in l
            if url in vistas or not (eh_rmc(local) or remoto_br):
                continue
            vistas.add(url)
            vaga = {"empresa": "Synopsys", "titulo": titulo, "localizacao": local,
                    "modelo_trabalho": "Remoto" if remoto_br else "Não informado", "url_vaga": url}
            vagas.append(vaga)
            log_vaga(vaga)
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Synopsys: {e}")
        return []

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

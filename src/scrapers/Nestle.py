# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

import re

from src.scrapers._ats import eh_rmc, eh_tech, get_html, log_vaga, somar_brutas

BASE = "https://jobdetails.nestle.com"
CIDADES = ["Campinas", "Cordeirópolis", "Americana", "Indaiatuba", "Jundiaí"]  # busca por cidade (filtro na fonte)


def raspar():
    """
    Nestlé (SuccessFactors clássico, HTML server-side) — busca por cidade.
    ⚠️ Sem match o site devolve vagas aleatórias do mundo → sempre conferir o local (RMC) + termo de tech.
    """
    print(f"Iniciando scraper da Nestlé em {BASE}/search/ (HTML via requests)")
    vagas, vistas = [], set()
    try:
        for cidade in CIDADES:
            soup = get_html(f"{BASE}/search/", params={"q": "", "locationsearch": cidade, "startrow": 0})
            linhas = soup.select("tr.data-row")
            somar_brutas(len(linhas))
            for tr in linhas:
                link = tr.select_one("a.jobTitle-link")
                local_tag = tr.select_one("span.jobLocation")
                if not link or not local_tag:
                    continue
                local = re.sub(r"\s+", " ", local_tag.get_text(" ", strip=True))
                titulo = link.get_text(strip=True)
                url = f"{BASE}{link['href']}"
                if url in vistas or not eh_rmc(local) or not eh_tech(titulo):
                    continue
                vistas.add(url)
                vaga = {"empresa": "Nestlé", "titulo": titulo, "localizacao": local,
                        "modelo_trabalho": "Não informado", "url_vaga": url}
                vagas.append(vaga)
                log_vaga(vaga)
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Nestlé: {e}")
        return []

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

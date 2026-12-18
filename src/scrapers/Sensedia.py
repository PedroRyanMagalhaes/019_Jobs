# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

import re

from src.scrapers._ats import somar_brutas, get_html, log_vaga

BASE = "https://sensedia.hire.trakstar.com"


def raspar():
    """Sensedia (Trakstar Hire) — HTML server-side via requests (sem navegador). Aceita Campinas."""
    print(f"Iniciando scraper da Sensedia em {BASE}/ (HTML via requests)")
    try:
        soup = get_html(f"{BASE}/")
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Sensedia: {e}")
        return []

    cards = soup.select(".js-careers-page-job-list-item")
    somar_brutas(len(cards))
    print(f"{len(cards)} vagas publicadas. Aplicando filtro...")
    vagas = []
    for card in cards:
        titulo = card.select_one(".js-job-list-opening-name")
        if not titulo:
            continue
        loc_tag = card.select_one(".js-job-list-opening-loc")
        meta_tag = card.select_one(".js-job-list-opening-meta")
        local = re.sub(r"\s*,\s*", ", ", loc_tag.get_text(" ", strip=True)) if loc_tag else ""
        meta = meta_tag.get_text(" ", strip=True).lower() if meta_tag else ""
        if "campinas" not in local.lower():
            continue

        modelo = "Remoto" if "fully remote" in meta else ("Híbrido" if "partially remote" in meta else "Presencial")
        href = card.get("data-href")
        vaga = {
            "empresa": "Sensedia",
            "titulo": titulo.get_text(strip=True),
            "localizacao": local,
            "modelo_trabalho": modelo,
            "url_vaga": f"{BASE}{href}" if href else "Link não disponível",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

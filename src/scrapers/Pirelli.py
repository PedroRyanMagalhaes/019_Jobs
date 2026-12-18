# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

import re

from src.scrapers._ats import somar_brutas, eh_rmc, eh_tech, get_html, log_vaga

BASE = "https://prl-prd-pc.lg.com.br"
BUSCA = f"{BASE}/Vagas/c/1D46EB9C-4170-4223-93B5-6A968E76A7EA/p/trabalheconosco/pt-BR/Busca/Vagas"


def _municipios(soup):
    """Cidades do filtro lateral ("Município ...") = cidades das vagas abertas (o card não traz o local)."""
    texto = re.sub(r"\s+", " ", (soup.select_one(".filtros") or soup).get_text(" ", strip=True))
    m = re.search(r"Munic[ií]pio (.+?)(?: Tipo de contrato| Área|$)", texto)
    return [c.strip() for c in re.split(r"\s{2,}|,", m.group(1))] if m else []


def raspar():
    """
    Pirelli Brasil (portal LG "Lugar de Gente", HTML server-side). Vagas: div.vaga > a[href*=Divulgacao].
    O card não tem cidade: usa a cidade do título ("... - CAMPINAS/SP") ou, se o filtro de município
    só tiver cidades da RMC, assume essa cidade. Empresa não-tech → só vagas com termo de tech.
    """
    print(f"Iniciando scraper da Pirelli em {BUSCA} (HTML via requests)")
    try:
        soup = get_html(BUSCA)
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Pirelli: {e}")
        return []

    municipios = _municipios(soup)
    so_rmc = bool(municipios) and all(eh_rmc(c) for c in municipios)
    cards = soup.select("div.vaga")
    somar_brutas(len(cards))
    print(f"{len(cards)} vagas publicadas (municípios no filtro: {municipios}). Aplicando filtro...")

    vagas = []
    for card in cards:
        link = card.select_one("a[href*='Divulgacao']")
        if not link:
            continue
        titulo = link.get_text(" ", strip=True)
        m = re.search(r"-\s*([^-/]+)/([A-Z]{2})\s*$", titulo)
        local = f"{m.group(1).strip().title()} - {m.group(2)}" if m else (municipios[0].title() if len(municipios) == 1 else "")
        if not (eh_rmc(local) or (not m and so_rmc)) or not eh_tech(titulo):
            continue
        vaga = {
            "empresa": "Pirelli",
            "titulo": titulo,
            "localizacao": local or "Campinas",
            "modelo_trabalho": "Não informado",
            "url_vaga": f"{BASE}{link['href']}",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import somar_brutas, eh_regiao, get_html, log_vaga

BASE = "https://search-careers.gm.com"
BUSCA = f"{BASE}/pt/cargos/?search=&country=Brazil&pagesize=100"
REMOTO = ("remote", "remoto", "remota")


def raspar():
    """General Motors — HTML server-side via requests (sem navegador). Região estendida (Indaiatuba, Sorocaba...) e remotas."""
    print(f"Iniciando scraper da General Motors em {BUSCA} (HTML via requests)")
    try:
        soup = get_html(BUSCA)
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da General Motors: {e}")
        return []

    cards = soup.select("div.card-job")
    somar_brutas(len(cards))
    print(f"{len(cards)} vagas no Brasil. Aplicando filtro...")
    vagas = []
    for card in cards:
        link = card.select_one("h2.card-title a")
        if not link:
            continue
        # Local = <li> da job-meta que tem o ícone map-marker
        local = None
        for li in card.select("ul.job-meta li.list-inline-item"):
            use = li.select_one("svg use")
            if use and "map-marker" in (use.get("xlink:href") or use.get("href") or ""):
                local = li.get_text(strip=True)
                break
        if not local:
            continue
        l = local.lower()
        if not eh_regiao(local) and not any(w in l for w in REMOTO):
            print(f"    ❌ Rejeitada (cidade não aceita: {local})")
            continue

        href = link.get("href", "")
        modelo = "Remoto" if any(w in l for w in REMOTO) else ("Híbrido" if "hybrid" in l or "híbrido" in l else "Presencial")
        vaga = {
            "empresa": "General Motors",
            "titulo": link.get_text(strip=True),
            "localizacao": local,
            "modelo_trabalho": modelo,
            "url_vaga": href if href.startswith("http") else f"{BASE}/{href.lstrip('/')}",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

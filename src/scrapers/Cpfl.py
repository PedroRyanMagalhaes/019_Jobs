# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

import re

from src.scrapers._ats import somar_brutas, get_html, log_vaga

BASE = "https://vagas.cpfl.com.br"


def raspar():
    """CPFL (SuccessFactors clássico) — HTML server-side via requests (sem navegador). Aceita só 'Campinas, BR'."""
    print(f"Iniciando scraper da CPFL em {BASE}/search/ (HTML via requests)")
    linhas, inicio, total = [], 0, None
    try:
        while True:
            soup = get_html(f"{BASE}/search/", params={"q": "", "startrow": inicio})
            lote = soup.select("tr.data-row")
            linhas.extend(lote)
            if total is None:
                rotulo = soup.select_one(".paginationLabel")
                nums = re.findall(r"\d+", rotulo.get_text(" ", strip=True)) if rotulo else []
                total = int(nums[-1]) if nums else len(lote)
            inicio += len(lote)
            if not lote or inicio >= total:
                break
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da CPFL: {e}")
        return []

    somar_brutas(len(linhas))

    print(f"{len(linhas)} vagas publicadas. Aplicando filtro 'Campinas, BR'...")
    vagas, vistas = [], set()
    for tr in linhas:
        link = tr.select_one("a.jobTitle-link")
        local_tag = tr.select_one("td.colLocation span.jobLocation") or tr.select_one("span.jobLocation")
        if not link or not local_tag:
            continue
        local = local_tag.get_text(strip=True)
        url = f"{BASE}{link['href']}"
        if local.lower() != "campinas, br" or url in vistas:
            continue
        vistas.add(url)
        vaga = {"empresa": "CPFL", "titulo": link.get_text(strip=True), "localizacao": local,
                "modelo_trabalho": "Não informado", "url_vaga": url}
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

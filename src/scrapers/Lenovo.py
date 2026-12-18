# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import get_html, log_vaga, somar_brutas

# Busca já filtrada (Brasil / São Paulo) — mesma URL do scraper antigo, paginando por jobOffset
BUSCA = ("https://jobs.lenovo.com/en_US/careers/SearchJobs/?13036=%5B12016606%5D&13036_format=6621"
         "&13037=%5B12019986%5D&13037_format=6622&listFilterMode=1&jobRecordsPerPage=10&jobOffset={offset}")
CIDADES = ("campinas", "indaiatuba", "jaguariuna", "jaguariúna")


def raspar():
    """Lenovo (Avature) — HTML server-side via requests (sem navegador). Campinas, Indaiatuba, Jaguariúna."""
    print("Iniciando scraper da Lenovo (HTML via requests)")
    vagas, offset = [], 0
    try:
        while True:
            soup = get_html(BUSCA.format(offset=offset))
            itens = soup.select("article.article--result")
            somar_brutas(len(itens))
            for item in itens:
                link = item.select_one("h3 > a")
                local_tag = item.select_one("div.article__header__text__subtitle > span")
                if not link or not local_tag:
                    continue
                local = local_tag.get_text(strip=True)
                if not any(c in local.lower() for c in CIDADES):
                    continue
                vaga = {
                    "empresa": "Lenovo",
                    "titulo": link.get_text(strip=True),
                    "localizacao": local,
                    "modelo_trabalho": "Híbrido",
                    "url_vaga": link.get("href"),
                }
                vagas.append(vaga)
                log_vaga(vaga)
            if not itens or not soup.select_one("a.paginationNextLink"):
                break
            offset += len(itens)
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Lenovo: {e}")
        return []

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

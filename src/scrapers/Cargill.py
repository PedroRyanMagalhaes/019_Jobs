# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, eh_tech, log_vaga, radancy_facet_vagas

BASE = "https://careers.cargill.com/en"
# Faceta de país "Brazil" do Radancy (id GeoNames, estável). A palavra-chave na URL NÃO filtra neste site.
FACETA_BRASIL = ("3469034", 2, "Brazil")


def raspar():
    """Cargill (Radancy) — busca AJAX com faceta Brasil; região de Campinas + tech."""
    print(f"Iniciando scraper da Cargill via busca Radancy ({BASE}, faceta Brazil)")
    try:
        itens = radancy_facet_vagas(BASE, *FACETA_BRASIL)
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Cargill: {e}")
        return []

    print(f"{len(itens)} vagas no Brasil. Aplicando filtro...")
    vagas, vistas = [], set()
    for titulo, local, url in itens:
        local = local.replace("\xa0", " ").strip()
        if url in vistas or not eh_rmc(local) or not eh_tech(titulo):
            continue
        vistas.add(url)
        vaga = {"empresa": "Cargill", "titulo": titulo, "localizacao": local,
                "modelo_trabalho": "Não informado", "url_vaga": url}
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

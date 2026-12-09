# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_rmc, eh_tech, log_vaga, vagascom_vagas


def raspar():
    """White Martins / Linde (VAGAS.com, HTML server-side) — região de Campinas + tech."""
    print("Iniciando scraper da White Martins em trabalheconosco.vagas.com.br/white-martins")
    try:
        itens = vagascom_vagas("white-martins")
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da White Martins: {e}")
        return []

    print(f"{len(itens)} vagas publicadas. Aplicando filtro...")
    vagas = []
    for titulo, local, url in itens:
        if not eh_rmc(local) or not eh_tech(titulo):
            continue
        vaga = {"empresa": "White Martins", "titulo": titulo, "localizacao": local,
                "modelo_trabalho": "Não informado", "url_vaga": url}
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

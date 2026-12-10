# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_banco_talentos, eh_regiao, eh_tech, log_vaga, successfactors_rmk_vagas

BASE = "https://careers.mahle.com"
BUSCAS = [{"optionsFacetsDD_country": "BR", "locale": "pt_BR"}]


def raspar():
    """Mahle (centro tecnológico em Jundiaí) — SuccessFactors careers.mahle.com, Brasil na fonte. Autopeças: só vagas de TI."""
    print(f"Iniciando scraper da Mahle via SuccessFactors ({BASE})")
    try:
        brutas = {}
        for params in BUSCAS:
            for titulo, local, url in successfactors_rmk_vagas(BASE, params):
                brutas.setdefault(url, (titulo, local))
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Mahle: {e}")
        return []

    print(f"{len(brutas)} vagas retornadas. Aplicando filtro...")
    vagas = []
    for url, (titulo, local) in brutas.items():
        remoto = "remot" in (titulo + " " + local).lower()
        if eh_banco_talentos(titulo) or not (eh_regiao(local) or remoto) or not eh_tech(titulo):
            continue
        vaga = {
            "empresa": "Mahle",
            "titulo": titulo,
            "localizacao": local,
            "modelo_trabalho": "Remoto" if remoto else "Não informado",
            "url_vaga": url,
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

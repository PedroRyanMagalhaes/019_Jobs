# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import avature_detalhe, avature_modelo, avature_feed, eh_banco_talentos, eh_regiao, eh_tech, log_vaga

BASE = "https://jobs.siemens.com/en_US/externaljobs"
TERMOS = ["Jundiai", "Campinas", "Sorocaba", "Piracicaba"]  # o feed corta em 20 itens: buscar por cidade e conferir o local no detalhe


def raspar():
    """Siemens (Jundiaí) — Avature jobs.siemens.com. Empresa grande não-tech: só vagas de TI (título ou área)."""
    print(f"Iniciando scraper da Siemens via feed Avature ({BASE})")
    try:
        ids = {}
        for termo in TERMOS:
            for titulo, id_vaga in avature_feed(BASE, termo):
                ids.setdefault(id_vaga, titulo)
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Siemens: {e}")
        return []

    print(f"{len(ids)} vagas candidatas. Conferindo local no detalhe...")
    vagas = []
    for id_vaga, titulo in ids.items():
        if eh_banco_talentos(titulo):
            continue
        try:
            url, campos = avature_detalhe(BASE, id_vaga)
        except Exception as e:
            print(f"    ⚠️ Detalhe indisponível ({titulo}): {e}")
            continue
        local = campos.get("Location(s)", "")
        modo = campos.get("Work mode", "")
        modelo = avature_modelo(modo, titulo)
        remoto = modelo == "Remoto" and "brazil" in local.lower()
        if not (eh_regiao(local) or remoto):
            continue
        if not eh_tech(titulo, campos.get("Field of work")):
            continue
        vaga = {
            "empresa": "Siemens",
            "titulo": titulo,
            "localizacao": local,
            "modelo_trabalho": modelo,
            "url_vaga": url,
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

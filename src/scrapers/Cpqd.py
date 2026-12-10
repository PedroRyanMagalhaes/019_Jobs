# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import eh_banco_talentos, eh_regiao, log_vaga, recruitee_vagas


def raspar():
    """CPqD (Campinas) — Recruitee 'cpqd', API pública. Instituto de P&D: aceita qualquer área na região + remotas."""
    print("Iniciando scraper do CPqD via API Recruitee (cpqd)")
    try:
        ofertas = recruitee_vagas("cpqd")
    except Exception as e:
        print(f"❌ Erro ao buscar vagas do CPqD: {e}")
        return []

    print(f"{len(ofertas)} vagas publicadas no total. Aplicando filtro...")
    vagas = []
    for o in ofertas:
        titulo = (o.get("title") or "").strip()
        local = o.get("location") or o.get("city") or ""
        remoto = bool(o.get("remote"))
        if eh_banco_talentos(titulo) or not (eh_regiao(local) or remoto):
            continue
        vaga = {
            "empresa": "CPqD",
            "titulo": titulo,
            "localizacao": "Remoto (Brasil)" if remoto and not eh_regiao(local) else (o.get("city") or local),
            "modelo_trabalho": "Remoto" if remoto else ("Híbrido" if o.get("hybrid") else "Presencial"),
            "url_vaga": o.get("careers_url") or f"https://cpqd.recruitee.com/o/{o.get('slug')}",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

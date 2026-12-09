# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import greenhouse_vagas, log_vaga


def _classificar(local):
    """Mesma regra do scraper antigo. Retorna o modelo, ou None se a vaga não entra."""
    l = local.lower().strip()
    if "híbrido" in l or "hibrido" in l:
        return "Híbrido"
    if "remoto" in l or "remote" in l:
        return "Remoto"
    if "campinas" in l:
        return "Híbrido"
    if l in ("brasil", "brazil"):  # vaga nacional/remota (evita "Osasco, Brasil")
        return "Remoto"
    return None


def raspar():
    """iFood (Greenhouse, board 'ifoodcarreiras') — API pública. Campinas + remotas/nacionais."""
    print("Iniciando scraper do iFood via API Greenhouse (board 'ifoodcarreiras')")
    try:
        jobs = greenhouse_vagas("ifoodcarreiras")
    except Exception as e:
        print(f"❌ Erro ao buscar vagas do iFood: {e}")
        return []

    print(f"{len(jobs)} vagas publicadas no total. Aplicando filtro...")
    vagas = []
    for job in jobs:
        local = ((job.get("location") or {}).get("name") or "").strip()
        modelo = _classificar(local)
        if not modelo:
            continue
        vaga = {
            "empresa": "Ifood",
            "titulo": (job.get("title") or "").strip(),
            "localizacao": local,
            "modelo_trabalho": modelo,
            # mesmo formato de URL do scraper antigo (carreiras.ifood → id do Greenhouse)
            "url_vaga": f"https://carreiras.Ifood.com.br/job/{job['id']}/",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

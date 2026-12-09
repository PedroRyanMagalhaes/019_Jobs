# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

from src.scrapers._ats import log_vaga, modelo_trabalho, successfactors_csb_vagas

BASE = "https://join.cnh.com"


def _modelo(resp):
    valor = resp.get("cust_WorkingMode")
    if isinstance(valor, list):
        valor = valor[0] if valor else None
    texto = (valor or "").lower()
    if "híbrido" in texto or "hibrido" in texto or "hybrid" in texto:
        return "Híbrido"
    if "remot" in texto:
        return "Remoto"
    if "presencial" in texto or "on-site" in texto or "onsite" in texto:
        return "Presencial"
    return modelo_trabalho(valor)


def raspar():
    """CNH Industrial (SuccessFactors CSB) — API interna com filtro Brasil na fonte. Aceita Sorocaba."""
    print(f"Iniciando scraper da CNH Industrial via API {BASE}/services/recruiting/v1/jobs (Brasil)")
    try:
        jobs = successfactors_csb_vagas(BASE, locale="pt_BR", facet_filters={"jobLocationCountry": ["Brasil"]})
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da CNH Industrial: {e}")
        return []

    print(f"{len(jobs)} vagas no Brasil. Aplicando filtro...")
    vagas = []
    for job in jobs:
        locais = [l.strip() for l in (job.get("jobLocationShort") or []) if l and l.strip()]
        texto = " / ".join(locais)
        if "sorocaba" not in texto.lower():
            print(f"    ❌ Rejeitada (local não aceito: {texto})")
            continue
        vaga = {
            "empresa": "CNH Industrial",
            "titulo": (job.get("unifiedStandardTitle") or "").strip(),
            "localizacao": texto,
            "modelo_trabalho": _modelo(job),
            # mesmo formato de URL do scraper antigo
            "url_vaga": f"{BASE}/job/{job.get('urlTitle')}/{job.get('id')}-en_US",
        }
        vagas.append(vaga)
        log_vaga(vaga)

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

import requests

from src.scrapers._ats import HEADERS, TIMEOUT, eh_rmc, modelo_trabalho, somar_brutas

# A Dell trocou o jobs.dell.com (Radancy) pelo Oracle Recruiting Cloud.
BASE = "https://enterpriseplatform.dell.com"
SITE = "CX_1001"
# Busca o Brasil inteiro (id do país no Oracle, o mesmo da URL ?locationId=300000000464831) e filtra a região aqui:
# assim dá para distinguir "site sem vaga nenhuma" (scraper quebrado -> alerta) de "nenhuma na região".
BRASIL_ID = "300000000464831"


def raspar():
    """Dell (Oracle Recruiting Cloud) — vagas do Brasil filtradas pela RMC (Hortolândia/Campinas). API JSON pública."""
    print(f"Iniciando scraper da Dell em {BASE}/hcmUI/CandidateExperience/en/sites/careers (via API)")
    try:
        finder = f"findReqs;siteNumber={SITE},limit=200,locationId={BRASIL_ID},sortBy=POSTING_DATES_DESC"
        resp = requests.get(
            f"{BASE}/hcmRestApi/resources/latest/recruitingCEJobRequisitions",
            params={"onlyData": "true", "expand": "requisitionList", "finder": finder},
            headers=HEADERS, timeout=TIMEOUT,
        )
        resp.raise_for_status()
        item = (resp.json().get("items") or [{}])[0]
    except Exception as e:
        print(f"❌ Erro ao buscar vagas da Dell: {e}")
        return []

    reqs = item.get("requisitionList") or []
    somar_brutas(len(reqs))
    print(f"{len(reqs)} vagas no Brasil. Aplicando filtro (RMC)...")
    vagas = []
    for r in reqs:
        if not eh_rmc(r.get("PrimaryLocation")):
            print(f"    ❌ Rejeitada (local não aceito: {r.get('PrimaryLocation')})")
            continue
        vaga = {
            "empresa": "Dell",
            "titulo": (r.get("Title") or "").strip(),
            "localizacao": r.get("PrimaryLocation") or "Hortolândia",
            "modelo_trabalho": modelo_trabalho(r.get("WorkplaceType"), "Não informado"),
            "url_vaga": f"{BASE}/hcmUI/CandidateExperience/en/sites/careers/job/{r['Id']}",
        }
        vagas.append(vaga)
        print(f"  [VAGA VÁLIDA] {vaga['titulo']} ({vaga['localizacao']}) -> {vaga['modelo_trabalho']}")

    print(f"\nAnálise finalizada. {len(vagas)} vagas selecionadas para salvar.")
    return vagas


if __name__ == "__main__":
    print(len(raspar()))

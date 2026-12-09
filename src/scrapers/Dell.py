# Ajusta o path quando executado diretamente
if __name__ == "__main__":
    import sys
    from pathlib import Path
    root_dir = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(root_dir))

import requests

from src.scrapers._ats import HEADERS, TIMEOUT, modelo_trabalho

# A Dell trocou o jobs.dell.com (Radancy) pelo Oracle Recruiting Cloud.
BASE = "https://enterpriseplatform.dell.com"
SITE = "CX_1001"
RAIO_KM = 50  # mesmo raio da busca antiga (Hortolândia, 50 km → pega Campinas e região)


def _location_id(nome):
    """Descobre o id de local do Oracle pelo nome (ex.: 'Hortolandia')."""
    resp = requests.get(
        f"{BASE}/hcmRestApi/resources/latest/recruitingCESearchAutoSuggestions",
        params={"expand": "all", "onlyData": "true", "finder": f"findByLoc;string={nome}", "limit": 20},
        headers=HEADERS, timeout=TIMEOUT,
    )
    resp.raise_for_status()
    for item in resp.json().get("items") or []:
        if item.get("Country") == "Brazil" and (item.get("City") or "").upper() == nome.upper():
            return item["Id"]
    raise RuntimeError(f"Local '{nome}' não encontrado no Oracle da Dell")


def raspar():
    """Dell (Oracle Recruiting Cloud) — vagas num raio de 50 km de Hortolândia. API JSON pública."""
    print(f"Iniciando scraper da Dell em {BASE}/hcmUI/CandidateExperience/en/sites/careers (via API)")
    try:
        loc_id = _location_id("Hortolandia")
        finder = (f"findReqs;siteNumber={SITE},limit=100,locationId={loc_id},"
                  f"radius={RAIO_KM},radiusUnit=KM,sortBy=POSTING_DATES_DESC")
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
    print(f"{item.get('TotalJobsCount', 0)} vagas num raio de {RAIO_KM} km de Hortolândia.")
    vagas = []
    for r in reqs:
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

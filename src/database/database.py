from datetime import date, datetime
from src.database.supabase_client import get_supabase


def inicializar_banco():
    """Verifica conexao com o Supabase (tabelas ja criadas via supabase_schema.sql)."""
    sb = get_supabase()
    sb.table("vagas").select("id").limit(1).execute()
    print("Conexao com Supabase verificada.")


def salvar_vaga(dados_vaga: dict) -> bool:
    """
    Insere vaga nova ou atualiza ultima_atualizacao se ja existir.
    Retorna True se era nova, False se ja existia.
    """
    sb = get_supabase()
    dados_vaga = dict(dados_vaga)
    dados_vaga["data_coleta"] = date.today().isoformat()
    dados_vaga["ultima_atualizacao"] = datetime.now().isoformat()
    dados_vaga.pop("id", None)

    res = sb.table("vagas").select("id").eq("url_vaga", dados_vaga["url_vaga"]).execute()
    if res.data:
        sb.table("vagas").update({"ultima_atualizacao": dados_vaga["ultima_atualizacao"]}).eq(
            "url_vaga", dados_vaga["url_vaga"]
        ).execute()
        return False

    sb.table("vagas").insert(dados_vaga).execute()
    print(f"Vaga nova salva: '{dados_vaga['titulo']}' ({dados_vaga.get('modelo_trabalho', 'N/A')})")
    return True


def iniciar_ciclo_scraping():
    print("Iniciando novo ciclo de scraping...")


def finalizar_ciclo_scraping(empresas_ok):
    """
    Move para vagas_removidas as vagas nao atualizadas hoje — mas SO das empresas
    cujo scraper funcionou neste ciclo: retornou >= 1 vaga, OU o site respondeu com vagas
    mas nenhuma passou no filtro de região/tech (aí as antigas fecharam de verdade).

    Por que: se um scraper quebra (timeout, layout mudou), ele retorna [] e
    nenhuma vaga dele e atualizada. Sem esse filtro, TODAS as vagas da empresa
    iam para vagas_removidas como se tivessem fechado (no run de 2026-12-08
    foram 403). Empresa com scraper vazio mantem as vagas ate voltar a funcionar
    (o e-mail de alerta de scrapers vazios avisa).

    empresas_ok: valores do campo `empresa` das vagas coletadas hoje
                 (ex.: {"Bosch", "Ambev Tech", "3M"}) + empresas "site OK, sem vaga na região"
                 (ver _ats.vagas_brutas e EMPRESA_NO_BANCO em config/settings.py).
    """
    print("Finalizando ciclo de scraping e limpando vagas antigas...")
    empresas_ok = sorted({e for e in (empresas_ok or []) if e})
    if not empresas_ok:
        print("Nenhum scraper retornou vagas neste ciclo — limpeza ignorada para preservar os dados.")
        return

    sb = get_supabase()
    data_hoje = datetime.now().date().isoformat()

    res = (
        sb.table("vagas").select("*")
        .lt("ultima_atualizacao", data_hoje)
        .in_("empresa", empresas_ok)
        .execute()
    )
    vagas_antigas = res.data

    preservadas = sb.table("vagas").select("empresa").lt("ultima_atualizacao", data_hoje).execute().data
    preservadas = [v["empresa"] for v in preservadas if v["empresa"] not in empresas_ok]
    if preservadas:
        print(f"🛡️  {len(preservadas)} vagas preservadas de empresas cujo site voltou vazio/quebrado hoje: "
              f"{sorted(set(preservadas))}")

    if not vagas_antigas:
        print("Nenhuma vaga antiga encontrada")
        return

    print(f"{len(vagas_antigas)} vagas para mover para removidas...")

    agora = datetime.now().isoformat()
    removidas = []
    for v in vagas_antigas:
        removidas.append({
            "empresa": v["empresa"],
            "titulo": v["titulo"],
            "localizacao": v.get("localizacao"),
            "modelo_trabalho": v.get("modelo_trabalho"),
            "url_vaga": v["url_vaga"],
            "classificacao_ia": v.get("classificacao_ia"),
            "data_coleta": v["data_coleta"],
            "data_remocao": agora,
            "motivo_remocao": "Nao encontrada no ultimo scraping",
        })

    sb.table("vagas_removidas").insert(removidas).execute()

    # Apaga em lotes (1 request por 100 URLs, em vez de 2 requests por vaga)
    urls = [v["url_vaga"] for v in vagas_antigas]
    for i in range(0, len(urls), 100):
        lote = urls[i:i + 100]
        sb.table("vagas").delete().in_("url_vaga", lote).execute()
        sb.table("vagas_filtradas").delete().in_("url_vaga", lote).execute()

    print(f"{len(vagas_antigas)} vagas movidas para vagas_removidas")


def contar_vagas() -> int:
    sb = get_supabase()
    res = sb.table("vagas").select("id", count="exact").execute()
    return res.count or 0


def contar_vagas_removidas() -> int:
    sb = get_supabase()
    res = sb.table("vagas_removidas").select("id", count="exact").execute()
    return res.count or 0

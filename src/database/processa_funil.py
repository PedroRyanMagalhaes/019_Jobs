import time
import json
import requests
from config.settings import GEMINI_API_KEY
from src.filtro_funil import filtrar_por_palavras_chave
from src.database.supabase_client import get_supabase


def criar_banco_filtrado(_db_path=None):
    """Compatibilidade: verifica tabela vagas_filtradas no Supabase."""
    sb = get_supabase()
    sb.table("vagas_filtradas").select("id").limit(1).execute()


def salvar_vaga_filtrada(_db_path, vaga_data, classificacao):
    """Insere ou atualiza vaga no Supabase com classificacao do funil."""
    sb = get_supabase()
    # vaga_data pode ser dict (Supabase) ou tuple (legado)
    if isinstance(vaga_data, dict):
        registro = {
            "empresa": vaga_data["empresa"],
            "titulo": vaga_data["titulo"],
            "localizacao": vaga_data.get("localizacao"),
            "modelo_trabalho": vaga_data.get("modelo_trabalho"),
            "url_vaga": vaga_data["url_vaga"],
            "classificacao_ia": vaga_data.get("classificacao_ia"),
            "data_coleta": vaga_data["data_coleta"],
            "ultima_atualizacao": vaga_data["ultima_atualizacao"],
            "classificacao_funil": classificacao,
        }
    else:
        # tuple: (id, empresa, titulo, localizacao, modelo_trabalho, url_vaga, classificacao_ia, data_coleta, ultima_atualizacao)
        registro = {
            "empresa": vaga_data[1],
            "titulo": vaga_data[2],
            "localizacao": vaga_data[3],
            "modelo_trabalho": vaga_data[4],
            "url_vaga": vaga_data[5],
            "classificacao_ia": vaga_data[6],
            "data_coleta": vaga_data[7],
            "ultima_atualizacao": vaga_data[8],
            "classificacao_funil": classificacao,
        }
    sb.table("vagas_filtradas").upsert(registro, on_conflict="url_vaga").execute()

# Função para chamar Gemini API em lote

def classificar_com_gemini(titulos_com_ids):
    if not titulos_com_ids:
        return {}
    
    # Extrair apenas os títulos para o prompt
    titulos = [item[1] for item in titulos_com_ids]
    
    # URL corrigida para usar gemini-2.5-flash
    url = f'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}'
    
    prompt = f"""Classifique cada título de vaga abaixo como "tech" (true) ou "non-tech" (false).
Vagas tech incluem: desenvolvimento, programação, dados, TI, engenharia de software, DevOps, etc.
Vagas non-tech incluem: vendas, limpeza, motorista, atendimento, etc.

Responda APENAS com um JSON válido no formato:
{{
    "Título da vaga 1": true,
    "Título da vaga 2": false
}}

Títulos para classificar:
{json.dumps(titulos, ensure_ascii=False, indent=2)}"""
    
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        # Pede JSON puro (sem markdown) — evita "Erro ao decodificar JSON"
        "generationConfig": {"responseMimeType": "application/json"},
    }

    # Retry com espera crescente: 503 ("high demand") e 429 costumam ser temporários.
    # Sem isso o lote inteiro caía como non-tech (só reclassificado no dia seguinte).
    for tentativa in range(1, 5):
        try:
            print(f"🤖 Enviando {len(titulos)} títulos para a Gemini API (tentativa {tentativa})...")
            response = requests.post(url, json=payload, timeout=120)

            if response.status_code == 200:
                resposta_text = response.json()['candidates'][0]['content']['parts'][0]['text']
                print(f"📋 Resposta da IA:\n{resposta_text}")
                if "```json" in resposta_text:
                    resposta_text = resposta_text.split("```json")[1].split("```")[0]
                elif "```" in resposta_text:
                    resposta_text = resposta_text.split("```")[1].split("```")[0]
                try:
                    return json.loads(resposta_text.strip())
                except json.JSONDecodeError as e:
                    print(f"❌ Erro ao decodificar JSON da IA: {e}")
            elif response.status_code in (429, 500, 502, 503, 504):
                print(f"⚠️ Gemini indisponível ({response.status_code}).")
            else:
                print(f"❌ Erro na API Gemini: {response.status_code} - {response.text}")
                return {}
        except Exception as e:
            print(f"❌ Erro ao chamar Gemini API: {e}")

        if tentativa < 4:
            espera = 15 * tentativa
            print(f"   ⏳ Tentando de novo em {espera}s...")
            time.sleep(espera)

    print("❌ Gemini falhou em todas as tentativas — lote fica para o próximo ciclo.")
    return {}

# Função auxiliar para remover vagas do banco filtrado que não estão mais no banco principal
# (REMOVIDA - agora essa lógica está no database.py na função finalizar_ciclo_scraping)

# Funil completo

# --------------------------------------------------------------------------
# Classificação persistida em vagas.classificacao_ia
#   'tech funil' | 'tech IA' | 'non-tech funil' | 'non-tech IA'  (NULL = ainda não classificada)
# Cada vaga é classificada UMA vez na vida: tech e non-tech ficam gravadas e
# nunca voltam para a Gemini. Se a Gemini falhar, a vaga continua NULL e é
# tentada de novo no próximo ciclo (antes ela se perdia para sempre).
# --------------------------------------------------------------------------
def _ler_todas(tabela, colunas, filtro=None):
    """Lê todas as linhas (o Supabase devolve no máx. 1000 por requisição)."""
    sb = get_supabase()
    linhas, inicio = [], 0
    while True:
        q = sb.table(tabela).select(colunas)
        if filtro:
            q = filtro(q)
        lote = q.range(inicio, inicio + 999).execute().data
        linhas.extend(lote)
        if len(lote) < 1000:
            return linhas
        inicio += 1000


def ler_vagas_pendentes():
    """Vagas ativas ainda sem classificação (de qualquer dia)."""
    return _ler_todas("vagas", "*", lambda q: q.is_("classificacao_ia", "null"))


def marcar_classificacao(urls, classificacao):
    """Grava a classificação em vagas.classificacao_ia (em lotes)."""
    urls = list(urls)
    sb = get_supabase()
    for i in range(0, len(urls), 100):
        sb.table("vagas").update({"classificacao_ia": classificacao}).in_("url_vaga", urls[i:i + 100]).execute()


def processar_funil():
    print("🔄 Iniciando processamento do Funil Inteligente...")
    criar_banco_filtrado()

    vagas = ler_vagas_pendentes()
    if not vagas:
        print("✅ Nenhuma vaga pendente de classificação. Funil ignorado.")
        return
    print(f"📊 {len(vagas)} vagas sem classificação")

    # Vagas que já estão em vagas_filtradas (classificadas antes desta coluna existir):
    # só copia a classificação, sem chamar a IA.
    ja_filtradas = {v["url_vaga"]: v["classificacao_funil"]
                    for v in _ler_todas("vagas_filtradas", "url_vaga,classificacao_funil")}
    herdadas = {}
    for v in vagas:
        if v["url_vaga"] in ja_filtradas:
            herdadas.setdefault(ja_filtradas[v["url_vaga"]], []).append(v["url_vaga"])
    for classificacao, urls in herdadas.items():
        marcar_classificacao(urls, classificacao)
    vagas = [v for v in vagas if v["url_vaga"] not in ja_filtradas]
    print(f"♻️  {sum(len(u) for u in herdadas.values())} já estavam em vagas_filtradas (classificação copiada)")
    print(f"🆕 {len(vagas)} vagas para classificar")

    aprovadas, reprovadas, duvidas = [], [], []
    for vaga in vagas:
        tipo = filtrar_por_palavras_chave(vaga["titulo"])
        (aprovadas if tipo == "tech" else reprovadas if tipo == "non-tech" else duvidas).append(vaga)

    print(f"✅ Aprovadas direto (palavras-chave): {len(aprovadas)}")
    print(f"❌ Reprovadas direto (palavras-chave): {len(reprovadas)}")
    print(f"❓ Enviando para IA: {len(duvidas)}")

    for vaga in aprovadas:
        salvar_vaga_filtrada(None, vaga, "tech funil")
    marcar_classificacao([v["url_vaga"] for v in aprovadas], "tech funil")
    marcar_classificacao([v["url_vaga"] for v in reprovadas], "non-tech funil")

    pendentes_ia = 0
    for i in range(0, len(duvidas), 20):
        lote = duvidas[i:i + 20]
        print(f"\n🤖 Processando lote {i // 20 + 1} ({len(lote)} vagas)...")
        resultado_ia = classificar_com_gemini([(v["id"], v["titulo"]) for v in lote])
        if not resultado_ia:
            pendentes_ia += len(lote)
            print("⏭️  Lote sem resposta da IA — fica sem classificação e volta no próximo ciclo.")
            continue

        tech, non_tech = [], []
        for vaga in lote:
            titulo = vaga["titulo"]
            if resultado_ia.get(titulo, resultado_ia.get(titulo.strip(), False)):
                salvar_vaga_filtrada(None, vaga, "tech IA")
                tech.append(vaga["url_vaga"])
                print(f"✅ Tech (IA): {titulo}")
            else:
                non_tech.append(vaga["url_vaga"])
                print(f"❌ Non-Tech (IA): {titulo}")
        marcar_classificacao(tech, "tech IA")
        marcar_classificacao(non_tech, "non-tech IA")

    if pendentes_ia:
        print(f"\n⚠️ {pendentes_ia} vagas ficaram sem classificação (IA indisponível) — serão tentadas no próximo ciclo.")
    print(f"\n🎉 Funil Inteligente concluído!")


if __name__ == "__main__":
    processar_funil()

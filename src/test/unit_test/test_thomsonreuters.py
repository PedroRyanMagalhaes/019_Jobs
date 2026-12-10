"""
Teste unitário para o scraper da THOMSONREUTERS
Valida o contrato do scraper (campos, URLs) e grava num SQLite isolado (não toca no Supabase).
"""
import sys
from pathlib import Path
import sqlite3
import os

root_dir = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(root_dir))

from src.scrapers import Thomsonreuters
from config.settings import SCRAPERS_SEM_ALERTA

CHAVE = "Thomsonreuters"
TEST_DB_FILE = "src/database/teste_thomsonreuters.db"
CAMPOS = ("empresa", "titulo", "localizacao", "modelo_trabalho", "url_vaga")


def criar_banco_teste():
    os.makedirs(os.path.dirname(TEST_DB_FILE), exist_ok=True)
    conn = sqlite3.connect(TEST_DB_FILE)
    conn.execute("""
    CREATE TABLE IF NOT EXISTS vagas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        empresa TEXT NOT NULL,
        titulo TEXT NOT NULL,
        localizacao TEXT,
        modelo_trabalho TEXT,
        url_vaga TEXT NOT NULL UNIQUE,
        classificacao_ia TEXT,
        data_coleta TEXT NOT NULL,
        ultima_atualizacao TEXT NOT NULL
    )
    """)
    conn.commit()
    conn.close()


def test_scraper():
    print(f"--- TESTANDO SCRAPER {CHAVE.upper()} ---")
    print(f"Usando banco de teste isolado: {TEST_DB_FILE}\n")

    criar_banco_teste()
    vagas_coletadas = Thomsonreuters.raspar()

    assert isinstance(vagas_coletadas, list), "❌ raspar() deve retornar uma lista"
    if CHAVE in SCRAPERS_SEM_ALERTA:
        if not vagas_coletadas:
            print("\n⚠️ 0 vagas — normal para esta empresa (está em SCRAPERS_SEM_ALERTA). Contrato OK.")
            return
    else:
        assert vagas_coletadas, "❌ Nenhuma vaga encontrada."

    # Contrato: 5 campos preenchidos, URL absoluta e única (é a chave de deduplicação)
    urls = set()
    for vaga in vagas_coletadas:
        for campo in CAMPOS:
            assert vaga.get(campo), f"❌ Campo '{campo}' vazio em {vaga}"
        assert vaga["url_vaga"].startswith("http"), f"❌ URL inválida: {vaga['url_vaga']}"
        assert vaga["url_vaga"] not in urls, f"❌ URL duplicada: {vaga['url_vaga']}"
        urls.add(vaga["url_vaga"])

    print(f"\n✅ SUCESSO! {len(vagas_coletadas)} vagas encontradas.")
    for i, vaga in enumerate(vagas_coletadas[:3], 1):
        print(f"  {i}. {vaga['titulo']} ({vaga['localizacao']}) -> {vaga['modelo_trabalho']}")

    conn = sqlite3.connect(TEST_DB_FILE)
    salvas = 0
    for vaga in vagas_coletadas:
        try:
            conn.execute("""
            INSERT INTO vagas (empresa, titulo, localizacao, modelo_trabalho, url_vaga, data_coleta, ultima_atualizacao)
            VALUES (?, ?, ?, ?, ?, DATE('now'), DATETIME('now'))
            """, tuple(vaga[c] for c in CAMPOS))
            salvas += 1
        except sqlite3.IntegrityError:
            pass
    conn.commit()
    conn.close()
    print(f"\nResumo: {salvas} vagas salvas em '{TEST_DB_FILE}'.")


if __name__ == "__main__":
    try:
        test_scraper()
    finally:
        if os.path.exists(TEST_DB_FILE):
            os.remove(TEST_DB_FILE)

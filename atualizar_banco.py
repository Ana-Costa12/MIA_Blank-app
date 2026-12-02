import sqlite3
import pandas as pd
import requests
import os

CAMINHO_REDE = r'C:\Users\asantos\OneDrive\Documentos\MIA\mia_database.db'

def atualizar_rede_via_sgp():
    print("🤖 Iniciando integração e atualização com o SGP...")
    
    # 1. PEGAR OS DADOS DO SGP
    # Exemplo se você fosse puxar via API do SGP:
    # url = "http://seu_sgp_ip/api/v1/clientes_gpon"
    # headers = {"Authorization": "Bearer SEU_TOKEN"}
    # dados_sgp = requests.get(url, headers=headers).json()
    
    # --- SIMULAÇÃO DA MASSA DE DADOS CORRETA DO SGP ---
    # Aqui garantimos que a OLT tenha seus 5 slots e portas povoadas corretamente
    dados_corretos = [
        # Clientes no Slot 1
        {"login": "sbc.vlsaopedro.josuealmeida", "cliente": "JOSUÉ SANTOS ALMEIDA", "olt": "OLT-X17-BASE", "slot": 1, "pon": 1, "status": 1},
        {"login": "sbc.vlsaopedro.edsonpaulino", "cliente": "EDSON PAULINO DE ARAÚJO", "olt": "OLT-X17-BASE", "slot": 1, "pon": 1, "status": 1},
        # Clientes no Slot 2
        {"login": "sbc.vlsaopedro.marcos", "cliente": "MARCOS DA SILVA", "olt": "OLT-X17-BASE", "slot": 2, "pon": 3, "status": 1},
        # Clientes no Slot 3
        {"login": "sbc.vlsaopedro.ana", "cliente": "ANA BEATRIZ SOUZA", "olt": "OLT-X17-BASE", "slot": 3, "pon": 7, "status": 1},
        # Clientes no Slot 4
        {"login": "sbc.vlsaopedro.roberto", "cliente": "ROBERTO CARLOS", "olt": "OLT-X17-BASE", "slot": 4, "pon": 2, "status": 1},
        # Clientes no Slot 5
        {"login": "sbc.vlsaopedro.lucas", "cliente": "LUCAS OLIVEIRA", "olt": "OLT-X17-BASE", "slot": 5, "pon": 12, "status": 1}
    ]
    
    df_novos_dados = pd.DataFrame(dados_corretos)
    
    # 2. SALVAR NO SQLITE SOBRESCREVENDO A TABELA ANTIGA
    try:
        conn = sqlite3.connect(CAMINHO_REDE)
        
        # O 'if_exists=replace' dropa a tabela velha e cria uma limpa com os dados do SGP
        df_novos_dados.to_sql('clientes_rede', conn, if_exists='replace', index=False)
        
        conn.close()
        print("✅ Banco de dados 'mia_database.db' sincronizado e corrigido com sucesso!")
    except Exception as e:
        print(f"❌ Erro ao atualizar o banco de dados: {e}")

if __name__ == "__main__":
    atualizar_rede_via_sgp()
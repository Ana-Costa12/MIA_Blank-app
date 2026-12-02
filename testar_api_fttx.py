import requests
import sqlite3
import time

# --- CONFIGURAÇÕES DE SESSÃO (COPIE DO SEU NAVEGADOR) ---
# Pegue esses valores no Chrome (na aba Network -> Headers -> Request Headers -> Cookie)
CSRF_TOKEN = "iYAbjwGatkJQau4HXdPxcwiV4ZbGUNB5pwllxLbUrGXXvsa75qGCx" 
SESSION_ID = "9i3y3ta08hepd407yqsgzu399n1lqptz" 
# --------------------------------------------------------

def sincronizar_base_mia():
    print("Iniciando sincronização com autenticação de sessão...")
    
    conn = sqlite3.connect('mia_database.db')
    cursor = conn.cursor()
    
    # Adicionamos o DROP TABLE para limpar qualquer estrutura antiga e evitar erros
    cursor.execute("DROP TABLE IF EXISTS clientes_rede")
    
    cursor.execute('''CREATE TABLE IF NOT EXISTS clientes_rede (
                        id_cliente INTEGER PRIMARY KEY AUTOINCREMENT, 
                        login TEXT, 
                        cliente TEXT, 
                        olt TEXT, 
                        phy_addr TEXT, 
                        status TEXT
                    )''')
    
    # Headers que simulam o seu navegador perfeitamente
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json",
        "X-CSRFToken": "iYAbjwGatkJQau4HXdPxcwiV4ZbGUNB5pwIIxLbUrGXXVsa75gGCxsGnQG2JgU2b"

,
        "Cookie": f"csrftoken={CSRF_TOKEN}; sessionid={SESSION_ID}",
        "Referer": "https://conectanetwork.sgp.tsmx.com.br/admin/network/olt/"
    }
    
    try:
        # 1. Busca OLTs
        url_olts = "https://conectanetwork.sgp.tsmx.com.br/api/fttx/olt/list/"
        resp_olts = requests.get(url_olts, headers=headers, timeout=15)
        resp_olts.raise_for_status()
        olts = resp_olts.json()
        
        print(f"✅ {len(olts)} OLTs localizadas.")
        
        for olt in olts:
            id_olt = olt.get("id")
            nome_olt = olt.get("name")
            print(f"Buscando ONUs na OLT {nome_olt}...")
            
            url_onus = f"https://conectanetwork.sgp.tsmx.com.br/api/fttx/olt/{id_olt}/onu/list/"
            resp_onus = requests.get(url_onus, headers=headers, timeout=30)
            
            if resp_onus.status_code == 200:
                dados_onus = resp_onus.json()
                if isinstance(dados_onus, list):
                    for onu in dados_onus:
                        login_final = onu.get('service_login') or onu.get('login') or "Sem login"
                        nome_cliente = onu.get('service_cliente') or "Não identificado"
                        phy = onu.get('phy_addr') or "Sem PHY"
                        
                        cursor.execute("INSERT INTO clientes_rede (login, cliente, olt, phy_addr, status) VALUES (?, ?, ?, ?, ?)", 
                                       (login_final, nome_cliente, nome_olt, phy, 'Ativo'))
                    print(f"   -> {len(dados_onus)} ONUs importadas.")
                else:
                    print(f"   ⚠️ OLT {nome_olt} retornou formato inválido.")
            else:
                print(f"   ❌ Erro na OLT {nome_olt}: Status {resp_onus.status_code}")
            
            time.sleep(1)

        conn.commit()
        print("\n✅ Sincronização concluída com sucesso!")

    except Exception as e:
        print(f"\n❌ Erro crítico: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    sincronizar_base_mia()
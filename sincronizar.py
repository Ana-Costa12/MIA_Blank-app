import os
import requests
import sqlite3
import time
from dotenv import load_dotenv
from requests.auth import HTTPBasicAuth

load_dotenv()

# --- CONFIGURAÇÕES ---
URL_BASE = "https://conectanetwork.sgp.tsmx.com.br"
USUARIO = os.getenv("SGP_USUARIO")
SENHA = os.getenv("SGP_SENHA")
CAMINHO_BD = r'C:\Users\asantos\OneDrive\Documentos\MIA\mia_database.db'

def salvar_dados(dados):
    conn = sqlite3.connect(CAMINHO_BD)
    cursor = conn.cursor()
    cursor.execute("DROP TABLE IF EXISTS clientes_rede")
    # Adicionadas as colunas de MAC, Plano, TX e RX
    cursor.execute('''CREATE TABLE clientes_rede 
                      (login TEXT, cliente TEXT, olt TEXT, slot TEXT, pon TEXT, posicao INTEGER, status INTEGER,
                       mac TEXT, plano TEXT, tx TEXT, rx TEXT)''')
    cursor.executemany("INSERT INTO clientes_rede VALUES (?,?,?,?,?,?,?,?,?,?,?)", dados)
    conn.commit()
    conn.close()

def realizar_requisicao_com_retry(url, auth, headers, timeout=90, max_retries=3):
    for tentativa in range(1, max_retries + 1):
        try:
            resp = requests.get(url, auth=auth, headers=headers, timeout=timeout)
            return resp
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
            print(f"   ⏳ Servidor lento... Tentativa {tentativa} de {max_retries}...")
            time.sleep(2)
    raise Exception("Timeout após múltiplas tentativas.")

def extrair_tudo():
    auth = HTTPBasicAuth(USUARIO, SENHA)
    headers = {"X-Requested-With": "XMLHttpRequest", "Accept": "application/json"}
    
    print("🚀 Iniciando extração total (Capturando MAC, Planos e Sinais)...")
    
    try:
        resp_olts = requests.get(f"{URL_BASE}/api/fttx/olt/list/", auth=auth, headers=headers, timeout=30)
        if resp_olts.status_code != 200:
            print(f"❌ Erro ao listar OLTs: {resp_olts.status_code}")
            return
            
        olts = resp_olts.json()
        todos_os_dados = []
        
        for olt in olts:
            id_olt = olt.get('id')
            nome_olt = olt.get('name')
            print(f"\n⏳ Processando OLT: {nome_olt}...")
            
            # 1. MAPEAMENTO DE INFRAESTRUTURA (PORTAS LIVRES)
            url_listar_pon = f"{URL_BASE}/api/fttx/olt/{id_olt}/pon/list/"
            try:
                resp_mapa = realizar_requisicao_com_retry(url_listar_pon, auth, headers, timeout=40)
                if resp_mapa.status_code == 200:
                    lista_pons = resp_mapa.json()
                    for porta in lista_pons:
                        nome_porta = str(porta.get('name', porta.get('descricao', porta.get('pon', '1'))))
                        if '/' in nome_porta:
                            partes = nome_porta.split('/')
                            slot_real = partes[-2].replace('PON', '').replace('SLOT', '').strip()
                            pon_real = partes[-1].replace('PON', '').strip()
                        else:
                            slot_real = str(porta.get('slot', '1'))
                            pon_real = nome_porta.replace('PON', '').strip()
                        
                        # Salvando porta vazia (Sinal TX/RX como N/A)
                        todos_os_dados.append((
                            "LIVRE", "PORTA SEM CLIENTE", nome_olt, slot_real, pon_real, 0, 0, "N/A", "N/A", "N/A", "N/A"
                        ))
                    print(f"   🛠️  Mapa Físico: {len(lista_pons)} portas mapeadas.")
            except Exception as e:
                print(f"   ⚠️  Erro no mapa físico: {e}")
            
            time.sleep(1)
            
            # 2. MAPEAMENTO DE CLIENTES E SINAIS
            url_onus = f"{URL_BASE}/api/fttx/olt/{id_olt}/onu/list/"
            try:
                resp_onus = realizar_requisicao_com_retry(url_onus, auth, headers, timeout=90)
                if resp_onus.status_code == 200:
                    lista_onus = resp_onus.json()
                    
                    for onu in lista_onus:
                        porta_raw = str(onu.get('pon', '1'))
                        if '/' in porta_raw:
                            partes = porta_raw.split('/')
                            slot = partes[-2].strip()
                            pon = partes[-1].strip()
                        else:
                            slot = '1'
                            pon = porta_raw.strip()
                        
                        posicao_onu = int(onu.get('onu_id', onu.get('posicao', onu.get('onuid', 0))))
                        
                        # --- CAPTURA DOS NOVOS DADOS TÉCNICOS ---
                        mac = str(onu.get('mac', onu.get('mac_address', onu.get('onu_mac', 'Não Informado'))))
                        plano = str(onu.get('plano', onu.get('service_plan', onu.get('plan_name', 'Não Informado'))))
                        tx = str(onu.get('tx', onu.get('tx_power', onu.get('power_tx', 'N/A'))))
                        rx = str(onu.get('rx', onu.get('rx_power', onu.get('power_rx', 'N/A'))))
                        
                        todos_os_dados.append((
                            str(onu.get('service_login', 'SEM_LOGIN')), 
                            str(onu.get('service_cliente', 'SEM_NOME')), 
                            nome_olt, slot, pon, posicao_onu, int(onu.get('service_status', 0)),
                            mac, plano, tx, rx
                        ))
                    print(f"   ✅  Clientes: {len(lista_onus)} ONUs processadas.")
            except Exception as e:
                print(f"   ❌ Erro na extração de clientes: {e}")
            
            time.sleep(1)

        if todos_os_dados:
            salvar_dados(todos_os_dados)
            print(f"\n🏁 Sincronização Concluída! {len(todos_os_dados)} registros com dados técnicos salvos.")
        
    except Exception as e:
        print(f"❌ Erro crítico: {e}")

if __name__ == "__main__":
    extrair_tudo()
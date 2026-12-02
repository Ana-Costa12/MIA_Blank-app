import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
import os
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv()

# --- 1. CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="MIA - Painel Central", page_icon="🤖", layout="wide", initial_sidebar_state="expanded")

# --- 2. CONTROLE DE ESTADO E NAVEGAÇÃO ---
if 'tema' not in st.session_state: st.session_state.tema = '🌙 Escuro (Jarvis)'
if 'pagina' not in st.session_state: st.session_state.pagina = 'PAINEL PRINCIPAL'

# Estados para o Mapa Interativo da OLT
if 'mapa_olt' not in st.session_state: st.session_state.mapa_olt = None
if 'mapa_slot' not in st.session_state: st.session_state.mapa_slot = None
if 'mapa_pon' not in st.session_state: st.session_state.mapa_pon = None

def set_pagina(nome_pagina): 
    st.session_state.pagina = nome_pagina

# --- 3. LÓGICA DE CSS E TEMAS ---
css_comum = " #MainMenu {visibility: hidden;} footer {visibility: hidden;} .stButton>button { width: 100%; transition: 0.3s; font-weight: bold; border-radius: 6px; } [data-testid='stMetricValue'] { font-size: 3rem !important; } .keep-card { border-radius: 8px; padding: 15px; margin-bottom: 15px; transition: 0.3s; word-wrap: break-word; } .keep-card:hover { transform: translateY(-3px); box-shadow: 0 8px 15px rgba(0,0,0,0.3); } .keep-header { font-size: 0.85em; margin-bottom: 8px; padding-bottom: 5px; opacity: 0.9; } .keep-body { font-size: 1em; white-space: pre-wrap; }"
css_escuro = ".stApp, [data-testid='stSidebar'] { background-color: #050a12 !important; font-family: 'Courier New', Courier, monospace !important; } h1, h2, h3, h4, p, span, div, label { color: #00E5FF !important; } h1 { text-transform: uppercase; letter-spacing: 2px; border-bottom: 1px solid #00E5FF; padding-bottom: 10px; } .stButton>button { background-color: rgba(0, 229, 255, 0.05); color: #00E5FF !important; border: 1px solid #00E5FF; } .stButton>button:hover { background-color: #00E5FF; color: #050a12 !important; box-shadow: 0 0 15px #00E5FF; } .keep-card { background-color: rgba(0, 229, 255, 0.05); border: 1px solid #00E5FF; border-left: 4px solid #00E5FF; } .keep-header { border-bottom: 1px dashed rgba(0, 229, 255, 0.3); }"
css_claro = ".stApp, [data-testid='stSidebar'] { background-color: #F4F4F9 !important; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif !important; } h1, h2, h3, h4, p, span, div, label { color: #4A148C !important; } h1 { text-transform: uppercase; letter-spacing: 2px; border-bottom: 2px solid #9C27B0; padding-bottom: 10px; } .stButton>button { background-color: #FFFFFF; color: #9C27B0 !important; border: 1px solid #CE93D8; } .keep-card { background-color: #FFFFFF; border: 1px solid #E1BEE7; border-left: 4px solid #9C27B0; }"

if st.session_state.tema == '☀️ Claro (Roxo)':
    st.markdown(f"<style>{css_comum} {css_claro}</style>", unsafe_allow_html=True)
    tema_graf, cor_critica, cor_outros = 'plotly_white', '#D84315', '#7B1FA2'
else:
    st.markdown(f"<style>{css_comum} {css_escuro}</style>", unsafe_allow_html=True)
    tema_graf, cor_critica, cor_outros = 'plotly_dark', '#FF5722', '#00E5FF'

# --- 4. BANCOS DE DADOS ---
CAMINHO_INCIDENTES = r'C:\Users\asantos\OneDrive\Documentos\MIA\incidentes.db'
CAMINHO_REDE = r'C:\Users\asantos\OneDrive\Documentos\MIA\mia_database.db'

def carregar_dados(query, db_path=CAMINHO_INCIDENTES):
    try:
        with sqlite3.connect(db_path, isolation_level=None) as conn:
            df = pd.read_sql_query(query, conn)
        return df
    except Exception as e: 
        st.error(f"⚠️ Erro na consulta do banco: {e}")
        return pd.DataFrame()

# --- GERADOR DE GRID HTML E MODAIS FLUTUANTES ---
def gerar_grid_html(df_onus, max_vagas=128):
    total_cadastrados = len(df_onus)
    
    # Se houver mais clientes do que o max_vagas padrão, expandimos a grade dinamicamente
    if total_cadastrados > max_vagas:
        max_vagas = total_cadastrados

    vagas_livres = max_vagas - total_cadastrados if max_vagas - total_cadastrados > 0 else 0
    
    onus_por_posicao = {}
    onus_sem_posicao_definida = []
    
    for _, row in df_onus.iterrows():
        pos = row.get('posicao', 0)
        if pd.notna(pos) and pos > 0 and pos <= max_vagas:
            onus_por_posicao[int(pos)] = row
        else:
            onus_sem_posicao_definida.append(row)
            
    # Construção do HTML sem identação para não quebrar o Markdown do Streamlit
    html = ""
    html += "<style>"
    html += ".onu-wrapper { position: relative; display: inline-block; width: 100%; }"
    html += ".onu-box { color: #fff; text-align: center; padding: 10px 0; border-radius: 4px; font-size: 13px; cursor: pointer; font-weight: bold; border: 1px solid rgba(0,0,0,0.3); transition: all 0.2s ease; }"
    html += ".onu-box:hover { filter: brightness(1.2); transform: scale(1.08); box-shadow: 0 4px 8px rgba(0,0,0,0.5); z-index: 10; }"
    html += ".onu-modal { visibility: hidden; opacity: 0; position: absolute; bottom: 135%; left: 50%; transform: translateX(-50%); background-color: #262730; border: 1px solid #555; z-index: 9999; padding: 15px; border-radius: 8px; width: 340px; box-shadow: 0 15px 35px rgba(0,0,0,0.8); color: #FAFAFA; text-align: left; font-family: 'Segoe UI', sans-serif; pointer-events: none; transition: opacity 0.2s; }"
    html += ".onu-modal::after { content: ''; position: absolute; top: 100%; left: 50%; margin-left: -8px; border-width: 8px; border-style: solid; border-color: #262730 transparent transparent transparent; }"
    html += ".onu-wrapper:hover .onu-modal { visibility: visible; opacity: 1; }"
    html += ".badge { padding: 3px 8px; border-radius: 4px; font-size: 11px; font-weight: bold; text-transform: uppercase; float: right; margin-top: -3px; }"
    html += ".badge-ativo { background-color: #4CAF50; color: white; }"
    html += ".badge-inativo { background-color: #F44336; color: white; }"
    html += "</style>"
    
    html += "<div style='background-color: rgba(255, 255, 255, 0.05); padding: 15px; border-radius: 8px; border: 1px solid rgba(255, 255, 255, 0.1);'>"
    html += "<div style='margin-bottom: 15px; font-size: 14px; color: inherit;'>"
    html += f"<strong>ONUs Vinculadas:</strong> {total_cadastrados} &nbsp;|&nbsp; <strong>Vagas na PON:</strong> {vagas_livres}"
    html += "</div>"
    html += "<div style='display: grid; grid-template-columns: repeat(16, 1fr); gap: 6px;'>"
    
    for i in range(1, max_vagas + 1):
        if i in onus_por_posicao:
            row = onus_por_posicao[i]
            status = row['status']
            cliente = str(row['cliente']).replace("'", "")
            login = str(row['login']).replace("'", "")
            mac = str(row['mac']) if 'mac' in row and pd.notna(row['mac']) else 'Não Informado'
            plano = str(row['plano']) if 'plano' in row and pd.notna(row['plano']) else 'Não Informado'
            tx = str(row['tx']) if 'tx' in row and pd.notna(row['tx']) else 'N/A'
            rx = str(row['rx']) if 'rx' in row and pd.notna(row['rx']) else 'N/A'
            
            bg_color = "#E53935" if status == 1 else "#FFC107"
            badge = "<span class='badge badge-ativo'>ATIVO</span>" if status == 1 else "<span class='badge badge-inativo'>INATIVO</span>"
                
            modal_content = f"<div style='font-size: 15px; margin-bottom: 10px; border-bottom: 1px solid #444; padding-bottom: 8px; font-weight: bold;'>Detalhes do Serviço (Pos. {i})</div>"
            modal_content += f"<div style='font-size: 13px; line-height: 1.8;'>"
            modal_content += f"<div style='display: flex;'><div style='width: 70px; color: #aaa;'>Cliente:</div> <div style='flex: 1;'>{cliente}</div></div>"
            modal_content += f"<div style='display: flex;'><div style='width: 70px; color: #aaa;'>Plano:</div> <div style='flex: 1;'>{plano}</div></div>"
            modal_content += f"<div style='display: flex;'><div style='width: 70px; color: #aaa;'>Login:</div> <div style='flex: 1;'>{login}</div></div>"
            modal_content += f"<div style='display: flex;'><div style='width: 70px; color: #aaa;'>MAC:</div> <div style='flex: 1;'>{mac}</div></div>"
            modal_content += f"<div style='display: flex;'><div style='width: 70px; color: #aaa;'>TX / RX:</div> <div style='flex: 1; color: #00E5FF; font-weight: bold;'>{tx} / {rx}</div></div>"
            modal_content += f"<div style='margin-top: 10px; padding-top: 10px; border-top: 1px solid #444;'><span style='color: #aaa;'>Status do Serviço:</span> {badge}</div>"
            modal_content += "</div>"
            
        elif onus_sem_posicao_definida:
            row = onus_sem_posicao_definida.pop(0)
            status = row['status']
            cliente = str(row['cliente']).replace("'", "")
            login = str(row['login']).replace("'", "")
            mac = str(row['mac']) if 'mac' in row and pd.notna(row['mac']) else 'Não Informado'
            plano = str(row['plano']) if 'plano' in row and pd.notna(row['plano']) else 'Não Informado'
            tx = str(row['tx']) if 'tx' in row and pd.notna(row['tx']) else 'N/A'
            rx = str(row['rx']) if 'rx' in row and pd.notna(row['rx']) else 'N/A'
            
            bg_color = "#E53935" if status == 1 else "#FFC107"
            badge = "<span class='badge badge-ativo'>ATIVO</span>" if status == 1 else "<span class='badge badge-inativo'>INATIVO</span>"
            
            modal_content = f"<div style='font-size: 15px; margin-bottom: 10px; border-bottom: 1px solid #444; padding-bottom: 8px; font-weight: bold;'>Detalhes do Serviço (S/ Posição)</div>"
            modal_content += f"<div style='font-size: 13px; line-height: 1.8;'>"
            modal_content += f"<div style='display: flex;'><div style='width: 70px; color: #aaa;'>Cliente:</div> <div style='flex: 1;'>{cliente}</div></div>"
            modal_content += f"<div style='display: flex;'><div style='width: 70px; color: #aaa;'>Plano:</div> <div style='flex: 1;'>{plano}</div></div>"
            modal_content += f"<div style='display: flex;'><div style='width: 70px; color: #aaa;'>Login:</div> <div style='flex: 1;'>{login}</div></div>"
            modal_content += f"<div style='display: flex;'><div style='width: 70px; color: #aaa;'>MAC:</div> <div style='flex: 1;'>{mac}</div></div>"
            modal_content += f"<div style='display: flex;'><div style='width: 70px; color: #aaa;'>TX / RX:</div> <div style='flex: 1; color: #00E5FF; font-weight: bold;'>{tx} / {rx}</div></div>"
            modal_content += f"<div style='margin-top: 10px; padding-top: 10px; border-top: 1px solid #444;'><span style='color: #aaa;'>Status:</span> {badge}</div>"
            modal_content += "</div>"
            
        else:
            bg_color = "#4CAF50" # Verde
            modal_content = f"<div style='font-size: 15px; margin-bottom: 10px; border-bottom: 1px solid #444; padding-bottom: 8px; font-weight: bold;'>Detalhes da Porta (Pos. {i})</div>"
            modal_content += f"<div style='font-size: 13px; color: #bbb;'>Nenhum contrato vinculado.<br>Porta livre e disponível para ativação.</div>"

        html += f"<div class='onu-wrapper'><div class='onu-box' style='background-color: {bg_color};'>{i}</div><div class='onu-modal'>{modal_content}</div></div>"

    html += "</div></div>"
    return html

# --- 5. SIDEBAR ---
with st.sidebar:
    st.markdown("### CONFIGURAÇÃO")
    tema = st.selectbox("🎨 TEMA", ['🌙 Escuro (Jarvis)', '☀️ Claro (Roxo)'], label_visibility="collapsed")
    if tema != st.session_state.tema: st.session_state.tema = tema; st.rerun()
    st.write("---")
    st.markdown("### NAVEGAÇÃO")
    st.button("📊 PAINEL PRINCIPAL", on_click=set_pagina, args=('PAINEL PRINCIPAL',))
    st.button("🧠 ANÁLISES DA IA", on_click=set_pagina, args=('ANÁLISES DA IA',))
    st.button("💬 MENSAGENS DM", on_click=set_pagina, args=('MENSAGENS DM',))
    st.button("🚧 TESTES E MIGRAÇÕES", on_click=set_pagina, args=('TESTES E MIGRAÇÕES',))
    st.button("📍 MAPA DE ROMPIMENTOS", on_click=set_pagina, args=('MAPA DE ROMPIMENTOS',))

# --- 6. CABEÇALHO ---
st.title("🤖 MONITORAMENTO INTELIGENTE DE ALARMES - MIA")
st.markdown(f"**STATUS:** `ONLINE` | **REDE:** `CONECTA NETWORK` | **TELA:** `{st.session_state.pagina}`")
if st.button("🔄 ATUALIZAR DADOS"): st.rerun()
st.write("---")

# --- 7. RENDERIZAÇÃO ---
if st.session_state.pagina == 'PAINEL PRINCIPAL':
    df_graf = carregar_dados("SELECT substr(data_registro, 1, 10) as Data, CASE WHEN categoria = '🚨 Incidente Real' THEN 'Falhas Críticas' ELSE 'Outros' END as Tipo, count(id) as Vol FROM incidentes WHERE data_registro IS NOT NULL GROUP BY Data, Tipo", db_path=CAMINHO_INCIDENTES)
    if not df_graf.empty:
        col_g, col_m = st.columns([8, 2])
        with col_g:
            fig = px.line(df_graf, x='Data', y='Vol', color='Tipo', markers=True, color_discrete_map={'Falhas Críticas': cor_critica, 'Outros': cor_outros})
            fig.update_layout(template=tema_graf, plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)
        with col_m:
            st.markdown(f"<h1 style='color: {cor_critica}'>{df_graf[df_graf.Tipo=='Falhas Críticas'].Vol.sum()}</h1><p>FALHAS CRÍTICAS</p>", unsafe_allow_html=True)
    st.subheader(">> LOG DE OCORRÊNCIAS")
    st.dataframe(carregar_dados("SELECT data_registro, equipamento, descricao, status, usuario FROM incidentes WHERE categoria = '🚨 Incidente Real' ORDER BY id DESC", db_path=CAMINHO_INCIDENTES), use_container_width=True, hide_index=True)

elif st.session_state.pagina == 'ANÁLISES DA IA':
    st.subheader(">> BASE DE CONHECIMENTO E DIAGNÓSTICOS N3")
    df_ia = carregar_dados("SELECT * FROM incidentes WHERE categoria = '🧠 Análises IA' ORDER BY id DESC", db_path=CAMINHO_INCIDENTES)
    if not df_ia.empty:
        colunas = st.columns(3)
        for index, row in df_ia.iterrows():
            with colunas[index % 3]:
                id_origem = row['codigo']
                alerta_texto = "Alerta não vinculado"
                if str(id_origem).isdigit():
                    busca = carregar_dados(f"SELECT descricao FROM incidentes WHERE id = {id_origem}", db_path=CAMINHO_INCIDENTES)
                    if not busca.empty: alerta_texto = busca['descricao'].iloc[0]
                st.markdown(f"""<div class="keep-card"><div style="background: rgba(255,87,34,0.1); padding: 5px; border-left: 3px solid #FF5722;"><small style="color: #FF5722;">🚨 <strong>ORIGEM:</strong></small><br><small style="color: #FF5722;">{alerta_texto[:100]}...</small></div><div class="keep-header">🤖 {row['usuario']} | {row['data_registro']}</div><div class="keep-body">{row['descricao']}</div></div>""", unsafe_allow_html=True)

elif st.session_state.pagina == 'MENSAGENS DM':
    df_dm = carregar_dados("SELECT * FROM incidentes WHERE categoria = '💬 Mensagens DM' ORDER BY id DESC", db_path=CAMINHO_INCIDENTES)
    if not df_dm.empty:
        for _, row in df_dm.iterrows():
            st.markdown(f"<div class='keep-card'><div class='keep-header'>👤 {row['usuario']} | {row['data_registro']}</div><div class='keep-body'>{row['descricao']}</div></div>", unsafe_allow_html=True)

elif st.session_state.pagina == 'TESTES E MIGRAÇÕES':
    st.subheader(">> REGISTROS DE MANUTENÇÃO MANUAL")
    st.dataframe(carregar_dados("SELECT data_registro, descricao, usuario FROM incidentes WHERE categoria = '🚧 Testes e Migrações' ORDER BY id DESC", db_path=CAMINHO_INCIDENTES), use_container_width=True, hide_index=True)

elif st.session_state.pagina == 'MAPA DE ROMPIMENTOS':
    st.subheader(">> MAPA VISUAL DE INFRAESTRUTURA")
    
    if os.path.exists(CAMINHO_REDE):
        df_olts = carregar_dados("SELECT DISTINCT olt FROM clientes_rede WHERE olt IS NOT NULL AND olt != '' ORDER BY olt ASC", db_path=CAMINHO_REDE)
        olt_list = df_olts['olt'].tolist() if not df_olts.empty else []
        
        if olt_list:
            olt_sel = st.selectbox("📍 Selecione a OLT para carregar o Mapa:", olt_list)
            if olt_sel != st.session_state.mapa_olt:
                st.session_state.mapa_olt = olt_sel
                st.session_state.mapa_slot = None
                st.session_state.mapa_pon = None
                st.rerun()
            
            st.write("---")
            col_chassi, col_onus = st.columns([1.2, 1])
            
            with col_chassi:
                st.markdown(f"#### 🖥️ Painel da OLT: `{olt_sel}`")
                st.caption("Clique no número da porta PON abaixo para visualizar as ONUs.")
                
                query_slots = f"SELECT DISTINCT CAST(slot AS INTEGER) as slot_num FROM clientes_rede WHERE olt = '{olt_sel}' AND slot IS NOT NULL ORDER BY slot_num ASC"
                df_slots = carregar_dados(query_slots, db_path=CAMINHO_REDE)
                
                if not df_slots.empty:
                    for slot in df_slots['slot_num']:
                        st.markdown(f"<div style='margin-top: 10px; font-weight: bold; border-bottom: 1px solid gray;'>Slot {slot}</div>", unsafe_allow_html=True)
                        
                        query_pons = f"SELECT DISTINCT CAST(pon AS INTEGER) as pon_num FROM clientes_rede WHERE olt = '{olt_sel}' AND CAST(slot AS INTEGER) = {slot} ORDER BY pon_num ASC"
                        df_pons = carregar_dados(query_pons, db_path=CAMINHO_REDE)
                        
                        if not df_pons.empty:
                            pon_list = df_pons['pon_num'].tolist()
                            num_pons = len(pon_list)
                            
                            colunas_por_linha = min(num_pons, 16)
                            cols = st.columns(colunas_por_linha)
                            
                            for idx, pon in enumerate(pon_list):
                                is_selected = (st.session_state.mapa_slot == slot and st.session_state.mapa_pon == pon)
                                btn_type = "primary" if is_selected else "secondary"
                                
                                with cols[idx % colunas_por_linha]:
                                    if st.button(str(pon), key=f"btn_{slot}_{pon}", type=btn_type, use_container_width=True):
                                        st.session_state.mapa_slot = slot
                                        st.session_state.mapa_pon = pon
                                        st.rerun()
                else:
                    st.warning("Nenhum Slot encontrado para esta OLT.")

            with col_onus:
                if st.session_state.mapa_slot is not None and st.session_state.mapa_pon is not None:
                    st.markdown(f"#### 📡 Slot {st.session_state.mapa_slot} / PON {st.session_state.mapa_pon}")
                    
                    query_clientes = f"""
                        SELECT login, cliente, status, posicao, mac, plano, tx, rx 
                        FROM clientes_rede 
                        WHERE olt = '{olt_sel}' 
                        AND CAST(slot AS INTEGER) = {st.session_state.mapa_slot} 
                        AND CAST(pon AS INTEGER) = {st.session_state.mapa_pon}
                        AND login != 'LIVRE'
                        ORDER BY posicao ASC
                    """
                    df_clientes = carregar_dados(query_clientes, db_path=CAMINHO_REDE)
                    
                    grid_html = gerar_grid_html(df_clientes)
                    st.markdown(grid_html, unsafe_allow_html=True)
                    
                    if not df_clientes.empty:
                        st.write("---")
                        st.caption("📋 **Lista de Clientes de Impacto:**")
                        st.dataframe(df_clientes[['cliente', 'login']], use_container_width=True, hide_index=True)
                else:
                    st.info("👈 Selecione uma porta PON no painel ao lado para carregar o mapa de ocupação.")
        else:
            st.warning("Nenhuma OLT identificada no banco de dados. Verifique a sincronização.")
    else:
        st.error(f"Banco de dados de Rede não encontrado em: {CAMINHO_REDE}")
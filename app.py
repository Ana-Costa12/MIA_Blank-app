import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px

# --- 1. CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="MIA - Painel Central", page_icon="🤖", layout="wide", initial_sidebar_state="expanded")

# --- 2. CONTROLE DE ESTADO ---
if 'tema' not in st.session_state: st.session_state.tema = '🌙 Escuro (Jarvis)'
if 'pagina' not in st.session_state: st.session_state.pagina = 'PAINEL PRINCIPAL'

def set_pagina(nome_pagina): st.session_state.pagina = nome_pagina

# --- 3. LÓGICA DE CSS E TEMAS ---
css_comum = """
    #MainMenu {visibility: hidden;} footer {visibility: hidden;}
    .stButton>button { width: 100%; transition: 0.3s; font-weight: bold; border-radius: 6px; }
    [data-testid="stMetricValue"] { font-size: 3rem !important; }
    .keep-card { border-radius: 8px; padding: 15px; margin-bottom: 15px; transition: 0.3s; word-wrap: break-word; }
    .keep-card:hover { transform: translateY(-3px); box-shadow: 0 8px 15px rgba(0,0,0,0.3); }
    .keep-header { font-size: 0.85em; margin-bottom: 8px; padding-bottom: 5px; opacity: 0.9; }
    .keep-body { font-size: 1em; white-space: pre-wrap; }
"""
css_escuro = """
    .stApp, [data-testid="stSidebar"] { background-color: #050a12 !important; font-family: 'Courier New', Courier, monospace !important; }
    h1, h2, h3, h4, p, span, div, label { color: #00E5FF !important; }
    h1 { text-transform: uppercase; letter-spacing: 2px; border-bottom: 1px solid #00E5FF; padding-bottom: 10px; }
    .stButton>button { background-color: rgba(0, 229, 255, 0.05); color: #00E5FF !important; border: 1px solid #00E5FF; }
    .stButton>button:hover { background-color: #00E5FF; color: #050a12 !important; box-shadow: 0 0 15px #00E5FF; }
    .keep-card { background-color: rgba(0, 229, 255, 0.05); border: 1px solid #00E5FF; border-left: 4px solid #00E5FF; }
    .keep-header { border-bottom: 1px dashed rgba(0, 229, 255, 0.3); }
"""
css_claro = """
    .stApp, [data-testid="stSidebar"] { background-color: #F4F4F9 !important; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif !important; }
    h1, h2, h3, h4, p, span, div, label { color: #4A148C !important; }
    h1 { text-transform: uppercase; letter-spacing: 2px; border-bottom: 2px solid #9C27B0; padding-bottom: 10px; }
    .stButton>button { background-color: #FFFFFF; color: #9C27B0 !important; border: 1px solid #CE93D8; }
    .keep-card { background-color: #FFFFFF; border: 1px solid #E1BEE7; border-left: 4px solid #9C27B0; }
"""

if st.session_state.tema == '☀️ Claro (Roxo)':
    st.markdown(f"<style>{css_comum} {css_claro}</style>", unsafe_allow_html=True)
    tema_graf, cor_critica, cor_outros = 'plotly_white', '#D84315', '#7B1FA2'
else:
    st.markdown(f"<style>{css_comum} {css_escuro}</style>", unsafe_allow_html=True)
    tema_graf, cor_critica, cor_outros = 'plotly_dark', '#FF5722', '#00E5FF'

# --- 4. BANCO DE DADOS ---
CAMINHO_BD = r'C:\Users\asantos\OneDrive\Documentos\MIA\incidentes.db'
def carregar_dados(query):
    try:
        conn = sqlite3.connect(CAMINHO_BD)
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df
    except: return pd.DataFrame()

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

# --- 6. CABEÇALHO E CORPO ---
st.title("🤖 MONITORAMENTO INTELIGENTE DE ALARMES - MIA")
st.markdown(f"**STATUS:** `ONLINE` | **REDE:** `CONECTA NETWORK` | **TELA:** `{st.session_state.pagina}`")
if st.button("🔄 ATUALIZAR DADOS"): st.rerun()
st.write("---")

# --- 7. RENDERIZAÇÃO DAS TELAS ---
if st.session_state.pagina == 'PAINEL PRINCIPAL':
    df_graf = carregar_dados("SELECT substr(data_registro, 1, 10) as Data, CASE WHEN categoria = '🚨 Incidente Real' THEN 'Falhas Críticas' ELSE 'Outros' END as Tipo, count(id) as Vol FROM incidentes WHERE data_registro IS NOT NULL GROUP BY Data, Tipo")
    if not df_graf.empty:
        col_g, col_m = st.columns([8, 2])
        with col_g:
            fig = px.line(df_graf, x='Data', y='Vol', color='Tipo', markers=True, color_discrete_map={'Falhas Críticas': cor_critica, 'Outros': cor_outros})
            fig.update_layout(template=tema_graf, plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)
        with col_m:
            st.markdown(f"<h1 style='color: {cor_critica}'>{df_graf[df_graf.Tipo=='Falhas Críticas'].Vol.sum()}</h1><p>FALHAS CRÍTICAS</p>", unsafe_allow_html=True)
    st.subheader(">> LOG DE OCORRÊNCIAS")
    st.dataframe(carregar_dados("SELECT data_registro, equipamento, descricao, status, usuario FROM incidentes WHERE categoria = '🚨 Incidente Real' ORDER BY id DESC"), use_container_width=True, hide_index=True)

elif st.session_state.pagina == 'ANÁLISES DA IA':
    st.subheader(">> BASE DE CONHECIMENTO E DIAGNÓSTICOS N3")
    df_ia = carregar_dados("SELECT * FROM incidentes WHERE categoria = '🧠 Análises IA' ORDER BY id DESC")
    if not df_ia.empty:
        colunas = st.columns(3)
        for index, row in df_ia.iterrows():
            with colunas[index % 3]:
                id_origem = row['codigo']
                alerta_texto = "Alerta não vinculado"
                if str(id_origem).isdigit():
                    busca = carregar_dados(f"SELECT descricao FROM incidentes WHERE id = {id_origem}")
                    if not busca.empty: alerta_texto = busca['descricao'].iloc[0]
                st.markdown(f"""<div class="keep-card"><div style="background: rgba(255,87,34,0.1); padding: 5px; border-left: 3px solid #FF5722;"><small style="color: #FF5722;">🚨 <strong>ORIGEM:</strong></small><br><small style="color: #FF5722;">{alerta_texto[:100]}...</small></div><div class="keep-header">🤖 {row['usuario']} | {row['data_registro']}</div><div class="keep-body">{row['descricao']}</div></div>""", unsafe_allow_html=True)

elif st.session_state.pagina == 'MENSAGENS DM':
    for _, row in carregar_dados("SELECT * FROM incidentes WHERE categoria = '💬 Mensagens DM' ORDER BY id DESC").iterrows():
        st.markdown(f"<div class='keep-card'><div class='keep-header'>👤 {row['usuario']} | {row['data_registro']}</div><div class='keep-body'>{row['descricao']}</div></div>", unsafe_allow_html=True)

elif st.session_state.pagina == 'TESTES E MIGRAÇÕES':
    st.subheader(">> REGISTROS DE MANUTENÇÃO MANUAL")
    st.dataframe(carregar_dados("SELECT data_registro, descricao, usuario FROM incidentes WHERE categoria = '🚧 Testes e Migrações' ORDER BY id DESC"), use_container_width=True, hide_index=True)
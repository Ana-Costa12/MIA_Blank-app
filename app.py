import streamlit as st
import pandas as pd
import sqlite3
import altair as alt

# Configuração da página (Mobile-friendly e responsivo)
st.set_page_config(page_title="NOC Control", page_icon="📡", layout="wide", initial_sidebar_state="auto")

CAMINHO_BD = r'C:\Users\asantos\OneDrive\Documentos\MIA\incidentes.db'

def carregar_dados():
    try:
        conn = sqlite3.connect(CAMINHO_BD)
        df_lido = pd.read_sql_query("SELECT * FROM incidentes", conn)
        conn.close()
        
        if not df_lido.empty:
            df_lido['data_registro'] = pd.to_datetime(df_lido['data_registro'])
            
            # --- BLINDAGEM CONTRA BANCO DE DADOS ANTIGO ---
            if 'categoria' not in df_lido.columns:
                df_lido['categoria'] = '🚨 Incidente Real'
            if 'interface' not in df_lido.columns:
                df_lido['interface'] = '-'
            if 'ip' not in df_lido.columns:
                df_lido['ip'] = '-'
                
        return df_lido
    except:
        return pd.DataFrame()

# =========================================================
# 🎛️ LAYOUT FIXO DO TOPO: TÍTULO À ESQUERDA, BOTÃO À DIREITA
# =========================================================
col_titulo, col_botao = st.columns([0.8, 0.2])

with col_titulo:
    st.markdown("<h2 style='margin-top: -15px; margin-bottom: 0px;'>📡 NOC Dashboard: Centro de Controle</h2>", unsafe_allow_html=True)
    st.markdown("<p style='color: gray; font-size: 14px;'>Monitoramento automatizado e gerenciamento silencioso</p>", unsafe_allow_html=True)

with col_botao:
    # O botão fica fixo no canto superior direito da tela
    if st.button("🔄 Sincronizar Painel", use_container_width=True):
        st.rerun()

st.divider()

# Carrega os dados do banco
df = carregar_dados()

if df.empty:
    st.info("Aguardando a chegada de logs do sistema...")
else:
    # =========================================================
    # 🧭 NOVO: MENU DE NAVEGAÇÃO LATERAL (SIDEBAR)
    # =========================================================
    st.sidebar.markdown("## 🧭 Menu de Navegação")
    opcao_tela = st.sidebar.radio(
        "Selecione a visualização:",
        ["🚨 Incidentes Reais", "📥 Mensagens DM", "🚧 Testes e Migrações"]
    )
    st.sidebar.divider()

    # --- TELA 1: INCIDENTES REAIS ---
    if opcao_tela == "🚨 Incidentes Reais":
        st.subheader("🚨 Painel de Falhas em Tempo Real")
        
        df_real = df[df['categoria'] == '🚨 Incidente Real'].sort_values(by='data_registro', ascending=False)
        
        if df_real.empty:
            st.success("Nenhuma falha real detectada no momento!")
        else:
            # Painel de Destaques dos 3 últimos
            st.markdown("### 🔥 Últimos Alertas")
            ultimos_3 = df_real.head(3)
            colunas_destaque = st.columns(3)
            
            for idx, row in enumerate(ultimos_3.itertuples()):
                if idx < 3:
                    with colunas_destaque[idx]:
                        if row.status == '🚨 Aberto':
                            st.error(f"**🛑 {row.equipamento}**\n\n{row.descricao}\n\n⏱️ {row.data_evento}")
                        else:
                            st.success(f"**✅ {row.equipamento}**\n\nResolvido\n\n⏱️ {row.data_evento}")
            
            st.divider()
            
            # --- NOVO: GRÁFICO EM MODO DE LINHA PURA (ESTILO TIMELINE) ---
            st.markdown("### 📈 Evolução Temporal (Incidentes vs Resoluções)")
            
            df_cronologico = df_real.sort_values(by='data_registro')
            df_timeline = df_cronologico.groupby(['data_registro', 'status']).size().unstack(fill_value=0)
            df_crescimento = df_timeline.cumsum().reset_index()
            
            if '🚨 Aberto' not in df_crescimento.columns: df_crescimento['🚨 Aberto'] = 0
            if '✅ Resolvido' not in df_crescimento.columns: df_crescimento['✅ Resolvido'] = 0
                
            df_melted = pd.melt(df_crescimento, id_vars=['data_registro'], 
                                value_vars=['🚨 Aberto', '✅ Resolvido'], 
                                var_name='Status', value_name='Quantidade')

            cores = alt.Scale(domain=['🚨 Aberto', '✅ Resolvido'], range=['#FF4B4B', '#00CC00'])
            
            # Alterado de mark_area para mark_line para aplicar o Modo de Linhas Puras
            grafico_linha = alt.Chart(df_melted).mark_line(
                strokeWidth=3, # Deixa a linha mais espessa e visível
                point=True     # Adiciona círculos nos pontos de dados para indicar os eventos
            ).encode(
                x=alt.X('data_registro:T', title='Linha do Tempo', axis=alt.Axis(format='%d/%m %H:%M')),
                y=alt.Y('Quantidade:Q', title='Volume Acumulado'),
                color=alt.Color('Status:N', scale=cores, legend=alt.Legend(orient='bottom')),
                tooltip=['data_registro:T', 'Status:N', 'Quantidade:Q']
            ).properties(height=350).interactive()
            
            st.altair_chart(grafico_linha, use_container_width=True)
            
            st.divider()
            
            # Tabela de Histórico
            st.markdown("### 📋 Histórico Completo")
            st.dataframe(df_real[['status', 'equipamento', 'interface', 'ip', 'descricao', 'data_evento']], use_container_width=True, hide_index=True)

    # --- TELA 2: MENSAGENS DM ---
    elif opcao_tela == "📥 Mensagens DM":
        st.subheader("📥 Caixa de Entrada: Mensagens Diretas (DM)")
        st.markdown("Mensagens enviadas diretamente pelos técnicos ao privado do bot.")
        
        df_dm = df[df['categoria'] == '💬 Reporte DM'].sort_values(by='data_registro', ascending=False)
        
        if df_dm.empty:
            st.info("Nenhuma mensagem recebida via DM até o momento.")
        else:
            st.dataframe(df_dm[['usuario', 'equipamento', 'descricao', 'data_registro']], use_container_width=True, hide_index=True)

    # --- TELA 3: TESTES E MIGRAÇÕES ---
    elif opcao_tela == "🚧 Testes e Migrações":
        st.subheader("🚧 Registro de Manutenções, Testes e Migrações")
        st.markdown("Alarmes gerados em grupo onde o bot foi marcado, isolados automaticamente para não distorcer as métricas reais.")
        
        df_testes = df[df['categoria'].isin(['🚧 Teste/Migração', '📝 Auditoria/Anotação'])].sort_values(by='data_registro', ascending=False)
        
        if df_testes.empty:
            st.info("Nenhum alarme de teste ou migração registrado.")
        else:
            st.dataframe(df_testes[['categoria', 'usuario', 'equipamento', 'descricao', 'data_registro']], use_container_width=True, hide_index=True)
import telebot
import sqlite3
import datetime
import os
import requests
import google.generativeai as genai
from dotenv import load_dotenv

# --- 1. CONFIGURAÇÃO ---
load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")
SGP_URL = os.getenv("SGP_URL")
SGP_APP = os.getenv("SGP_APP")
SGP_TOKEN = os.getenv("SGP_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

bot = telebot.TeleBot(TOKEN)
BOT_USERNAME = f"@{bot.get_me().username}"
CAMINHO_BD = r'C:\Users\asantos\OneDrive\Documentos\MIA\incidentes.db'

# --- 2. CÉREBRO N3 ---
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    modelo_generativo = genai.GenerativeModel('gemini-2.5-flash')
else:
    modelo_generativo = None

def gerar_explicacao_tecnica(texto_alarme):
    if not modelo_generativo: return None
    prompt = f"""
    Analista de Suporte N3. Rede: OLTs ZTE/Huawei, ONTs TP-Link, MikroTik, FTTx.
    Alarme: "{texto_alarme}"
    REGRA: Responda APENAS com a estrutura abaixo. Sem saudações.
    1. 🔍 Diagnóstico: [Explicação técnica direta e focada em até 2 frases]
    2. 🛠️ POP (Ação N1): [Instrução prática e exata para troubleshooting]
    """
    try:
        resposta = modelo_generativo.generate_content(prompt, generation_config={"temperature": 0.2})
        return resposta.text
    except Exception as e:
        return None

def init_db():
    conn = sqlite3.connect(CAMINHO_BD)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS incidentes
                      (id INTEGER PRIMARY KEY AUTOINCREMENT, data_registro TEXT, data_evento TEXT, equipamento TEXT,
                       interface TEXT, ip TEXT, descricao TEXT, codigo TEXT,
                       severidade TEXT, status TEXT, duracao TEXT, usuario TEXT,
                       origem TEXT, categoria TEXT)''')
    conn.commit()
    conn.close()

# --- 3. FUNÇÕES AUXILIARES ---
def salvar_no_banco(data_reg, data_ev, equip, inter, ip, desc, cod, sev, stat, dur, user, orig, cat):
    conn = sqlite3.connect(CAMINHO_BD)
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO incidentes (data_registro, data_evento, equipamento, interface, ip, descricao, codigo, severidade, status, duracao, usuario, origem, categoria) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                   (data_reg, data_ev, equip, inter, ip, desc, cod, sev, stat, dur, user, orig, cat))
    id_inserido = cursor.lastrowid
    conn.commit()
    conn.close()
    return id_inserido # Retornamos o ID para vincular na análise da IA

def explicar_no_chat(mensagem, texto, id_referencia=None):
    msg_analise = bot.reply_to(mensagem, "⏳ *Analisando...*", parse_mode="Markdown")
    explicacao = gerar_explicacao_tecnica(texto)
    
    if explicacao:
        bot.edit_message_text(f"🤖 **Análise N3**\n\n{explicacao}", chat_id=mensagem.chat.id, message_id=msg_analise.message_id, parse_mode="Markdown")
        
        # Grava a resposta da IA com o ID do incidente original no campo 'codigo'
        data_registro = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = sqlite3.connect(CAMINHO_BD)
        cursor = conn.cursor()
        cursor.execute('''INSERT INTO incidentes (data_registro, equipamento, descricao, usuario, categoria, codigo) 
                          VALUES (?, ?, ?, ?, ?, ?)''', 
                       (data_registro, "IA", explicacao, "@MIA_N3", "🧠 Análises IA", str(id_referencia)))
        conn.commit()
        conn.close()

# --- 4. ROTEAMENTO ---
@bot.message_handler(content_types=['text'])
def monitorar_alarmes(mensagem):
    if mensagem.text.startswith('/'): return

    texto = mensagem.text.strip()
    texto_lower = texto.lower()
    eh_alarme_padrao = "❌ Problema:" in texto or "✅ Resolvido:" in texto
    usuario = f"@{mensagem.from_user.username}" if mensagem.from_user.username else mensagem.from_user.first_name
    data_registro = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # ROTA GRUPO
    if mensagem.chat.type != 'private':
        if BOT_USERNAME.lower() in texto_lower and eh_alarme_padrao:
            id_incidente = salvar_no_banco(data_registro, "-", "Alarme Grupo", "-", "-", texto, "-", "🔴 Alta", "🚨 Aberto", "-", usuario, mensagem.chat.title, "🚨 Incidente Real")
            explicar_no_chat(mensagem, texto, id_incidente)
        return

    # ROTA DM (PRIVADO)
    else:
        origem = "Chat Privado"
        if eh_alarme_padrao:
            id_incidente = salvar_no_banco(data_registro, "-", "Alarme DM", "-", "-", texto, "-", "🔴 Alta", "🚨 Aberto", "-", usuario, origem, "💬 Mensagens DM")
            explicar_no_chat(mensagem, texto, id_incidente)
        elif "@mia" in texto_lower:
            salvar_no_banco(data_registro, "-", "Anotação Manual", "-", "-", texto, "-", "⚪ Info", "Anotação", "-", usuario, origem, "🚧 Testes e Migrações")
            bot.reply_to(mensagem, "✅ *Anotação guardada em Testes e Migrações!*", parse_mode="Markdown")
        else:
            salvar_no_banco(data_registro, "-", "Conversa", "-", "-", texto, "-", "⚪ Info", "Info", "-", usuario, origem, "💬 Mensagens DM")

init_db()
print("🚀 MIA Operacional: Roteamento de precisão (Vínculo ID Ativo).")
bot.infinity_polling()
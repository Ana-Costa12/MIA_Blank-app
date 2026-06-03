
import telebot
import sqlite3
import datetime
import re

TOKEN = '7647286427:AAHwKLoemrRrDiuiiu-LRJKdZPNX1CFgLTI' # <--- NÃO ESQUEÇA O SEU TOKEN
bot = telebot.TeleBot(TOKEN)
BOT_USERNAME = f"@{bot.get_me().username}"

CAMINHO_BD = r'C:\Users\asantos\OneDrive\Documentos\MIA\incidentes.db'

def init_db():
    conn = sqlite3.connect(CAMINHO_BD)
    cursor = conn.cursor()
    # Adicionadas as colunas 'ip' e 'interface'
    cursor.execute('''CREATE TABLE IF NOT EXISTS incidentes
                      (id INTEGER PRIMARY KEY AUTOINCREMENT,
                       data_registro TEXT,
                       data_evento TEXT,
                       equipamento TEXT,
                       interface TEXT,
                       ip TEXT,
                       descricao TEXT,
                       codigo TEXT,
                       severidade TEXT,
                       status TEXT,
                       duracao TEXT,
                       usuario TEXT,
                       origem TEXT)''')
    conn.commit()
    conn.close()

@bot.message_handler(content_types=['text'])
def monitorar_alarmes(mensagem):
    texto = mensagem.text.strip()
    linhas = [linha.strip() for linha in texto.split('\n') if linha.strip()]
    eh_privado = mensagem.chat.type == 'private'
    
    equipamento, descricao, data_evento = "Desconhecido", "Sem descrição", "Desconhecida"
    codigo, severidade, status, duracao = "-", "⚪ Info", "Desconhecido", "-"
    
    # NOVAS VARIÁVEIS
    interface = "-"
    ip = "-"
    
    eh_alarme_padrao = False

    # --- ROTEADOR E CAÇADOR REGEX ---
    if "❌ Problema:" in texto:
        eh_alarme_padrao, status, severidade = True, "🚨 Aberto", "🔴 Alta"
        match_equip = re.search(r"Problema: em\s+(.*)", texto)
        if match_equip: equipamento = match_equip.group(1).strip()
        match_data = re.search(r"Inicio do Problema as\s+(.*)", texto)
        if match_data: data_evento = match_data.group(1).strip()

    elif "✅ Resolvido:" in texto:
        eh_alarme_padrao, status, severidade = True, "✅ Resolvido", "🟢 Normalizada"
        match_equip = re.search(r"Resolvido: em\s+(.*)", texto)
        if match_equip: equipamento = match_equip.group(1).strip()
        match_data = re.search(r"Problema Resolvido as\s+(.*)", texto)
        if match_data: data_evento = match_data.group(1).strip()
        match_duracao = re.search(r"Este Problema Durou:\s+(.*)", texto)
        if match_duracao: duracao = match_duracao.group(1).strip()

    if eh_alarme_padrao:
        if len(linhas) > 1: descricao = linhas[1]
        for linha in linhas:
            if linha.startswith("⚠️"): codigo = linha.replace("⚠️", "").strip()
            elif linha.startswith("✅") and "Resolvido:" not in linha: codigo = linha.replace("✅", "").strip()
        
        # 🕵️‍♂️ CAÇADORES DE DADOS GRANULARES (Roda em qualquer alarme padrão)
        # Caça IP
        match_ip = re.search(r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b", texto)
        if match_ip: ip = match_ip.group(0)
            
        # Caça Interface
        match_int = re.search(r"Interface\s+(.*?):", texto)
        if match_int: interface = match_int.group(1).strip()
        
        usuario = f"@{mensagem.from_user.username}" if mensagem.from_user.username else mensagem.from_user.first_name
        origem = mensagem.chat.title if mensagem.chat.title else "Chat Privado"
        data_registro = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        salvar_no_banco(data_registro, data_evento, equipamento, interface, ip, descricao, codigo, severidade, status, duracao, usuario, origem)
        
        if eh_privado:
            bot.reply_to(mensagem, f"✅ Alerta catalogado!\nEquipamento: {equipamento}\nIP: {ip}\nInterface: {interface}")
            
    elif eh_privado:
        status, severidade = "🚨 Aberto", "🔴 Alta"
        equipamento = "Reporte Manual (DM)"
        descricao = texto
        data_evento = datetime.datetime.now().strftime("%H:%M:%S, em %Y.%m.%d")
        data_registro = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        usuario = f"@{mensagem.from_user.username}" if mensagem.from_user.username else mensagem.from_user.first_name
        origem = "Chat Privado"
        
        salvar_no_banco(data_registro, data_evento, equipamento, interface, ip, descricao, codigo, severidade, status, duracao, usuario, origem)
        bot.reply_to(mensagem, "📥 Seu reporte manual foi registrado e enviado para o painel!")

def salvar_no_banco(data_registro, data_evento, equipamento, interface, ip, descricao, codigo, severidade, status, duracao, usuario, origem):
    conn = sqlite3.connect(CAMINHO_BD)
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO incidentes 
                      (data_registro, data_evento, equipamento, interface, ip, descricao, codigo, severidade, status, duracao, usuario, origem) 
                      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                   (data_registro, data_evento, equipamento, interface, ip, descricao, codigo, severidade, status, duracao, usuario, origem))
    conn.commit()
    conn.close()
    print(f"[LOG] {equipamento} | Int: {interface} | IP: {ip}")

init_db()
print("🤖 Bot Detetive rodando! Pronto para caçar IPs e Interfaces.")
bot.infinity_polling()
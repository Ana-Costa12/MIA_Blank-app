
import sqlite3

# O caminho exato do seu banco de dados atual
CAMINHO_BD = r'C:\Users\asantos\OneDrive\Documentos\MIA\incidentes.db'

def atualizar_banco():
    print("⏳ Lendo a estrutura atual do banco de dados...")
    conn = sqlite3.connect(CAMINHO_BD)
    cursor = conn.cursor()
    
    # Pergunta ao SQLite quais colunas existem hoje
    cursor.execute("PRAGMA table_info(incidentes)")
    colunas = [info[1] for info in cursor.fetchall()]
    
    print(f"📋 Colunas encontradas: {colunas}\n")
    
    # Injeta a coluna 'origem' se estiver faltando
    if 'origem' not in colunas:
        print("🔨 Adicionando coluna 'origem'...")
        cursor.execute("ALTER TABLE incidentes ADD COLUMN origem TEXT DEFAULT 'Chat Privado'")
        
    # Injeta a coluna 'categoria' se estiver faltando
    if 'categoria' not in colunas:
        print("🔨 Adicionando coluna 'categoria'...")
        cursor.execute("ALTER TABLE incidentes ADD COLUMN categoria TEXT DEFAULT 'Operação'")
        
    conn.commit()
    conn.close()
    print("\n✅ Banco de dados atualizado com sucesso e sem perda de dados!")

if __name__ == '__main__':
    atualizar_banco()

import sqlite3
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
import joblib

# O caminho do seu banco
CAMINHO_BD = r'C:\Users\asantos\OneDrive\Documentos\MIA\incidentes.db'

def carregar_dados_nlp():
    print("⏳ Extraindo histórico de mensagens da Conecta Network...")
    conn = sqlite3.connect(CAMINHO_BD)
    
    # Vamos buscar apenas o que importa para o NLP: o texto e a categoria que ele pertence
    df = pd.read_sql_query("SELECT descricao, categoria FROM incidentes", conn)
    conn.close()
    
    # Remove qualquer linha que tenha vindo vazia por engano
    df = df.dropna(subset=['descricao'])
    return df

def treinar_modelo_nlp():
    df = carregar_dados_nlp()
    
    # Em ML, chamamos a pergunta de X e a resposta de y
    X = df['descricao']
    y = df['categoria']
    
    print(f"📚 Iniciando os estudos com {len(X)} incidentes registrados...")
    
    # Construindo o cérebro artificial
    pipeline = Pipeline([
        # O vetorizador ignora palavras inúteis em português
        ('tfidf', TfidfVectorizer(stop_words=['o', 'a', 'que', 'de', 'em', 'da', 'do', 'na', 'no'])),
        # O algoritmo de classificação
        ('classificador', RandomForestClassifier(random_state=42))
    ])
    
    # A MÁGICA ACONTECE AQUI: A IA estuda a correlação entre as palavras e as categorias
    print("🧠 Treinando a rede neural (Processando linguagem natural)...")
    pipeline.fit(X, y)
    
    # Salvando o cérebro treinado em um arquivo .pkl para o bot usar depois
    joblib.dump(pipeline, 'cerebro_nlp.pkl')
    
    print("\n✅ Treinamento concluído com SUCESSO!")
    print("💾 Arquivo 'cerebro_nlp.pkl' gerado na sua pasta.")
    print("Agora o seu bot já tem um cérebro pronto para ser acoplado!")

if __name__ == '__main__':
    treinar_modelo_nlp()
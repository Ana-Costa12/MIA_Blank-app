
import google.generativeai as genai
import os
from dotenv import load_dotenv

# Carrega a sua chave do arquivo .env
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    print("⚠️ Chave GEMINI_API_KEY não encontrada no .env!")
    exit()

# Configura a conexão
genai.configure(api_key=GEMINI_API_KEY)

print("🔍 Consultando a nuvem do Google...\n")

try:
    print("✅ Modelos de texto liberados para a sua chave:")
    # Pede a lista oficial para o servidor
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            print(f"- {m.name}")
except Exception as e:
    print(f"❌ Erro ao consultar a API: {e}")
@echo off
echo Iniciando os sistemas do NOC...

:: Entra na pasta do seu projeto
cd C:\Users\asantos\OneDrive\Documentos\MIA\

:: Inicia o Bot silenciosamente em segundo plano
start /b python bot.py

:: Inicia o Painel do Streamlit e abre o navegador automaticamente
start /b python -m streamlit run app.py

exit
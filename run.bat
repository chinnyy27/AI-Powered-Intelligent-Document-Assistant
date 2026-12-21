@echo off
cd /d "%~dp0"

start "Streamlit Server" /B py -m streamlit run app.py --server.headless true

timeout /t 5 /nobreak >nul

start "" chrome --kiosk http://localhost:8501
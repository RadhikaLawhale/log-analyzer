@echo off
setlocal
cd /d "%~dp0"
set "OLLAMA_HOST=127.0.0.1:11434"
set "OLLAMA_MODELS=%CD%\.runtime\models"
curl.exe -fsS http://127.0.0.1:11434/api/tags >nul 2>&1 || start "Local Ollama" /min ".runtime\ollama\ollama.exe" serve
curl.exe -fsS http://127.0.0.1:8501/_stcore/health >nul 2>&1 || start "Log analyzer" /min ".runtime\python.exe" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --browser.gatherUsageStats false --server.fileWatcherType none
for /L %%i in (1,1,30) do (
    curl.exe -fsS http://127.0.0.1:11434/api/tags >nul 2>&1 && curl.exe -fsS http://127.0.0.1:8501/_stcore/health >nul 2>&1 && goto ready
    timeout /t 1 /nobreak >nul
)
echo Check the Local Ollama and Log analyzer windows for startup errors.
pause
exit /b 1
:ready
start "" http://127.0.0.1:8501

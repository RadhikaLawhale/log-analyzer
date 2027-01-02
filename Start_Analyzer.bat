@echo off
setlocal
cd /d "%~dp0"
title AI Linux Log Analyzer
echo Starting SQLite-enabled AI Log Analyzer...
if exist ".venv\Scripts\python.exe" goto check_env
where py >nul 2>&1
if errorlevel 1 goto try_python
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
if errorlevel 1 goto try_python
py -3 -m venv ".venv"
if errorlevel 1 goto failed
goto check_env
:try_python
python -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
if errorlevel 1 goto needs_python
python -m venv ".venv"
if errorlevel 1 goto failed
:check_env
".venv\Scripts\python.exe" -c "import streamlit" >nul 2>&1
if not errorlevel 1 goto run
echo Installing Python packages. Internet is needed for the first launch.
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
:run
".venv\Scripts\python.exe" check_database.py
if errorlevel 1 goto failed
echo Close any previous Streamlit application before starting this version.
echo Open http://127.0.0.1:8501 in your browser.
".venv\Scripts\python.exe" -m streamlit run app.py --global.developmentMode false --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
if errorlevel 1 goto failed
exit /b 0
:needs_python
echo Python 3.10 or newer is required. Install Python and reopen this folder.
pause
exit /b 1
:failed
echo Startup failed. Review the error above. Do not delete your database.
pause
exit /b 1

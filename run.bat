@echo off
setlocal

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo .venv non trovata. Crea prima l'ambiente virtuale con:
    echo python -m venv .venv
    pause
    exit /b 1
)

".venv\Scripts\python.exe" "src\main.py" run

pause

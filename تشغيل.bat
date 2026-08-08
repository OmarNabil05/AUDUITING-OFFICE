@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Starting Practice Management...
echo UI: http://127.0.0.1:3333/
echo Requires ODBC Driver 17 or 18 for SQL Server
cd /d "%~dp0backend"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
python run_app.py
pause

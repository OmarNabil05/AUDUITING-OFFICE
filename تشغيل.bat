@echo off
cd /d "%~dp0backend"
echo تشغيل نظام إدارة الممارسة...
echo الواجهة: http://127.0.0.1:2223/
python -m uvicorn api_server:app --host 0.0.0.0 --port 2223
pause

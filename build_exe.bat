@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================
echo  Building PracticeManagement.exe
echo  Requires: Python + pip + ODBC 17/18 at runtime
echo ============================================

python -m pip install --upgrade pip
python -m pip install pyinstaller uvicorn fastapi starlette pydantic pyodbc python-jose passlib python-multipart

if not exist "dist" mkdir dist
if exist "build" rmdir /s /q build
if exist "dist\PracticeManagement" rmdir /s /q "dist\PracticeManagement"

python -m PyInstaller --noconfirm --clean PracticeManagement.spec
if errorlevel 1 (
  echo BUILD FAILED
  pause
  exit /b 1
)

REM Ensure writable config folder next to exe
if not exist "dist\PracticeManagement\config" mkdir "dist\PracticeManagement\config"
if exist "config\settings.json" copy /Y "config\settings.json" "dist\PracticeManagement\config\settings.json" >nul

echo.
echo DONE: dist\PracticeManagement\PracticeManagement.exe
echo Open the folder and run PracticeManagement.exe
echo First time: set DB in Settings / تهيئة الجداول
echo Prerequisite: Microsoft ODBC Driver 17 or 18 for SQL Server
echo.
pause

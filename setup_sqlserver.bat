@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "%~dp0.venv\Scripts\python.exe" goto :install
where py >nul 2>nul
if errorlevel 1 (
  python -m venv "%~dp0.venv"
) else (
  py -3 -m venv "%~dp0.venv"
)
if errorlevel 1 goto :error
:install
"%~dp0.venv\Scripts\python.exe" -m pip install -r "%~dp0services\ai-pipeline-service\requirements.txt"
if errorlevel 1 goto :error
if not exist "%~dp0.env" copy "%~dp0.env.example" "%~dp0.env" >nul
cd /d "%~dp0services\ai-pipeline-service"
"%~dp0.venv\Scripts\python.exe" setup_sqlserver.py --seed
if errorlevel 1 goto :error
echo [OK] SQL Server san sang. Mo SSMS: .\SQLEXPRESS / Windows Authentication / WarRemnantsVoice
pause
exit /b 0
:error
echo [ERROR] Kiem tra SQL Server Express, ODBC Driver 18 va file .env.
pause
exit /b 1

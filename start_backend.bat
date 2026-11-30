@echo off
chcp 65001 >nul
title [WarRemnantsVoice] - Backend FastAPI (Port 8000)
echo ==========================================================
echo  🎖️ KHOI DONG BACKEND AI PIPELINE SERVICE (PORT 8000)
echo ==========================================================
cd /d "%~dp0services\ai-pipeline-service"

set "PY_CMD=%~dp0.venv\Scripts\python.exe"
if exist "%PY_CMD%" goto :run_server

echo [INFO] Dang tao moi truong Python rieng...
where py >nul 2>nul
if errorlevel 1 (
    python -m venv "%~dp0.venv"
) else (
    py -3 -m venv "%~dp0.venv"
)
if errorlevel 1 goto :setup_error
"%PY_CMD%" -m pip install -r requirements.txt
if errorlevel 1 goto :setup_error

:run_server
echo [INFO] Su dung Python tai: %PY_CMD%
echo [INFO] Kiem tra ket noi SQL Server...
"%PY_CMD%" -c "import pyodbc" >nul 2>nul
if errorlevel 1 (
    "%PY_CMD%" -m pip install -r requirements.txt
    if errorlevel 1 goto :setup_error
)
"%PY_CMD%" -c "from app.db.database import engine; from sqlalchemy import text; c=engine.connect(); print('[SQL Server]', c.scalar(text('SELECT DB_NAME()'))); c.close()"
if errorlevel 1 goto :database_error
echo [INFO] Dang khoi dong FastAPI tai http://0.0.0.0:8000 ...
echo ==========================================================
"%PY_CMD%" -m uvicorn main_fastapi:app --host 0.0.0.0 --port 8000 --reload
pause
exit /b

:setup_error
echo [ERROR] Khong the cai dat Backend. Kiem tra Python va ket noi Internet.
pause
exit /b 1

:database_error
echo [ERROR] Chua ket noi duoc SQL Server. Bat SQL Server SQLEXPRESS va chay setup_sqlserver.bat.
pause
exit /b 1

@echo off
chcp 65001 >nul
title [WarRemnantsVoice] - Frontend React Vite (Port 5173)
echo ==========================================================
echo  🌐 KHOI DONG FRONTEND REACT + VITE (PORT 5173)
echo ==========================================================
cd /d "%~dp0services\frontend"

if not exist "node_modules" (
    echo [INFO] Dang cai dat thu vien Frontend...
    call npm ci
    if errorlevel 1 goto :setup_error
)

echo.
echo [INFO] Dang chay Vite Dev Server tai http://localhost:5173
echo ==========================================================
call npm run dev -- --strictPort
pause
exit /b

:setup_error
echo [ERROR] Khong the cai dat Frontend. Kiem tra Node.js va ket noi Internet.
pause
exit /b 1

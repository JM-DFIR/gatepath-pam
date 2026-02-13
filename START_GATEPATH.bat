@echo off
echo Starting GatePath PASGP...

echo.
echo [1/2] Starting Backend (WSL)...
wsl -d Ubuntu -e bash -c "cd ~/projects/gatepath-pasgp && sudo docker compose up -d"

timeout /t 10 /nobreak >nul

echo.
echo [2/2] Starting Frontend...
cd C:\dev\gatepath-pasgp\frontend
start cmd /k "npm run dev"

echo.
echo ========================================
echo   GatePath PASGP Started!
echo ========================================
echo   Backend:  http://localhost:8000
echo   Frontend: http://localhost:3000
echo ========================================
pause
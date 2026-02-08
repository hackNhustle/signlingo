@echo off
echo ========================================
echo    SignLingo - Full Stack Startup
echo ========================================
echo.

echo Starting Backend Server (Flask)...
cd /d "c:\Users\ayaan shaikh\Documents\thadomal-coll\backend"
start "Backend Server" cmd /k "python app.py"

echo Waiting for backend to start...
timeout /t 3 /nobreak > nul

echo Starting Frontend Server (React + Vite)...
cd /d "c:\Users\ayaan shaikh\Documents\thadomal-coll\frontend"
start "Frontend Server" cmd /k "npm run dev"

echo.
echo ========================================
echo    Servers Starting...
echo ========================================
echo.
echo Backend:  http://localhost:5002
echo Frontend: http://localhost:3000
echo API Docs: http://localhost:5002/docs/
echo Test:     http://localhost:3000/test-connection
echo.
echo Press any key to open browser...
pause > nul

echo Opening browser...
start http://localhost:3000

echo.
echo Both servers are running!
echo Press Ctrl+C in each terminal to stop servers.
echo.
pause
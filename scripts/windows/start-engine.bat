@echo off
REM Starts the SwaraMath engine in Docker Desktop. Double-click me.
cd /d "%~dp0..\.."
if not exist docker\.env copy docker\.env.example docker\.env >nul
echo Starting SwaraMath engine. The first start downloads and builds a lot; it can take 20-40 minutes.
echo Leave this window open while you use the app. Close it or run stop-engine.bat to stop.
docker compose -f docker\compose.yaml up --build
pause

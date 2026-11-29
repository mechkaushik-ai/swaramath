@echo off
REM Stops the SwaraMath engine. Your analysed songs stay in the data folder.
cd /d "%~dp0..\.."
docker compose -f docker\compose.yaml down
pause

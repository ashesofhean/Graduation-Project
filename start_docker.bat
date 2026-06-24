@echo off
REM Docker 基础设施启动脚本
echo Starting Docker infrastructure services...
cd /d "D:\Graduation Project"
docker compose up -d
echo.
echo Waiting for services to be ready...
timeout /t 10 /nobreak >nul
echo.
echo Services status:
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
echo.
echo All infrastructure services are running!
pause

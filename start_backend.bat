@echo off
REM RAG Backend 启动脚本
REM 使用 D:\sofa\python\python.exe (安装了所有依赖的 Python)

cd /d "D:\Graduation Project\backend"
echo ============================================
echo   RAG Knowledge Q&A System - Backend
echo ============================================
echo.
echo Starting FastAPI server on http://0.0.0.0:8000
echo.
D:\sofa\python\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
pause

@echo off
REM RAG Frontend 启动脚本
REM 使用 PowerShell -ExecutionPolicy Bypass 来绕过执行策略

cd /d "D:\Graduation Project\frontend"
echo ============================================
echo   RAG Knowledge Q&A System - Frontend
echo ============================================
echo.
echo Starting React dev server on http://localhost:3000
echo.
powershell -ExecutionPolicy Bypass -Command "npm start"
pause

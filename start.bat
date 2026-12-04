@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Budget Controller

docker info >nul 2>nul
if errorlevel 1 (
  echo Docker nao esta rodando. Abra o Docker Desktop e tente de novo.
  pause
  exit /b 1
)

docker compose up -d --build || (pause & exit /b 1)

echo.
echo  Budget Controller: http://127.0.0.1:8000
echo  Dados: %~dp0data\finance.db
echo  Para encerrar: stop.bat
echo.
timeout /t 2 >nul
start "" http://127.0.0.1:8000

@echo off
chcp 65001 >nul
cd /d "%~dp0"
set FAILED=0

echo === Backend ===
docker build -q --target backend-test -t budget-controller-backend-test . || (pause & exit /b 1)
docker run --rm budget-controller-backend-test || set FAILED=1

echo.
echo === Frontend ===
docker build -q --target frontend-test -t budget-controller-frontend-test . || (pause & exit /b 1)
docker run --rm budget-controller-frontend-test || set FAILED=1

echo.
if %FAILED%==1 (echo Testes falharam.) else (echo Todos os testes passaram.)
pause
exit /b %FAILED%

@echo off
echo Запуск Shift Manager...
echo.
echo 1. Запускаю backend (Flask)...
start "Shift Manager Backend" cmd /k "cd backend && python app.py"
timeout /t 3 >nul
echo 2. Открываю браузер...
start http://localhost:5000
echo.
echo Готово! Приложение открылось в браузере.
echo Backend: http://localhost:5000
echo.
echo Для остановки закройте окна терминала.
pause

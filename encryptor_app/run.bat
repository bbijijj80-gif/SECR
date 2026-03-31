@echo off
title ШИФРОВАЛЬЗИК - Запуск
color 0A

echo ========================================
echo    🔐 ШИФРОВАЛЬЗИК - Супер Защита 🔐
echo ========================================
echo.

REM Проверка наличия Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ОШИБКА: Python не найден!
    echo Установите Python с https://www.python.org/
    pause
    exit /b 1
)

echo [OK] Python найден
echo.

REM Установка зависимостей
echo Установка необходимых библиотек...
pip install cryptography --quiet
if %errorlevel% neq 0 (
    echo Предупреждение: Возможны проблемы с установкой cryptography
)

echo.
echo Запуск приложения...
echo.

python "%~dp0encryptor.py"

if %errorlevel% neq 0 (
    echo.
    echo ОШИБКА при запуске приложения!
    pause
)

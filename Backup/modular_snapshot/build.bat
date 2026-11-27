@echo off
setlocal EnableExtensions EnableDelayedExpansion
for /f "tokens=2" %%c in ('chcp') do set "OLD_CP=%%c"
chcp 65001 >nul
title Сборка Spellcraft Diner Deluxe в один .exe

echo.
echo ============================================================
echo   Spellcraft Diner Deluxe - сборка одного .exe файла
echo   (PyInstaller, режим --onefile: всё в одном файле)
echo ============================================================
echo.

cd /d "%~dp0"

set "APP_NAME=SpellcraftDiner"
set "SCRIPT=main.py"
set "BUILD_DIR=build"
set "DIST_DIR=dist"
set "ASSETS_DIR=%CD%\assets"

rem ---------------- 1. Ищем Python ----------------
set "PYEXE=python"
python --version >nul 2>&1
if errorlevel 1 set "PYEXE=py -3"

%PYEXE% --version >nul 2>&1
if errorlevel 1 (
    echo [ОШИБКА] Python не найден.
    echo Установите Python 3.10+ и не забудьте включить "Add Python to PATH".
    if not "%~1"=="nopause" pause
    exit /b 1
)

for /f "tokens=*" %%v in ('%PYEXE% --version 2^>^&1') do set "PYVER=%%v"
echo [1/5] Python: %PYVER%

rem ---------------- 2. PyInstaller ----------------
%PYEXE% -m pip --version >nul 2>&1
if errorlevel 1 (
    echo [ОШИБКА] pip не найден. Переустановите Python с pip.
    if not "%~1"=="nopause" pause
    exit /b 1
)

%PYEXE% -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo [2/5] Ставлю PyInstaller, это займёт минуту...
    %PYEXE% -m pip install --upgrade pyinstaller
    if errorlevel 1 (
        echo [ОШИБКА] Не удалось установить PyInstaller.
        if not "%~1"=="nopause" pause
        exit /b 1
    )
) else (
    echo [2/5] PyInstaller уже установлен.
)

rem ---------------- 3. Проверяем папку assets ----------------
echo [3/5] Проверяю папку assets...
set "ADD_ASSETS="
if exist "%ASSETS_DIR%" (
    set "ADD_ASSETS=--add-data "%ASSETS_DIR%;assets""
    if exist "%ASSETS_DIR%\boss\*.png" (echo     боссы: найдены PNG) else (echo     [ВНИМАНИЕ] нет PNG в assets\boss - боссов не будет)
    if exist "%ASSETS_DIR%\menu\*.*" (echo     фон меню: найден) else (echo     [ВНИМАНИЕ] нет файла фона в assets\menu)
    for %%m in (menu game shop) do (
        if exist "%ASSETS_DIR%\music\%%m.mp3" (
            echo     музыка %%m.mp3: найдена
        ) else (
            echo     [ВНИМАНИЕ] нет assets\music\%%m.mp3
        )
    )
) else (
    echo     [ВНИМАНИЕ] Папки assets рядом с build.bat нет. Игра соберётся без ассетов.
)

rem ---------------- 4. Собираем exe ----------------
set "ICON_ARG="
if exist "%ASSETS_DIR%\icon.ico" set "ICON_ARG=--icon %ASSETS_DIR%\icon.ico"

echo [4/5] Собираю %APP_NAME%.exe, это может занять пару минут...
echo.

%PYEXE% -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --windowed ^
    --name "%APP_NAME%" ^
    %ADD_ASSETS% ^
    --hidden-import arcade ^
    --hidden-import pyglet ^
    --hidden-import pyglet.image ^
    %ICON_ARG% ^
    --distpath "%DIST_DIR%" ^
    --workpath "%BUILD_DIR%\work" ^
    --specpath "%BUILD_DIR%" ^
    "%SCRIPT%"

if errorlevel 1 (
    echo.
    echo [ОШИБКА] Сборка не удалась. Смотрите сообщения выше.
    if not "%~1"=="nopause" pause
    exit /b 1
)

rem ---------------- 5. Копируем exe и assets ----------------
copy /Y "%DIST_DIR%\%APP_NAME%.exe" "%~dp0%APP_NAME%.exe" >nul

rem Копия assets рядом с exe: игра читает её первой, поэтому новых боссов
rem и фон меняем без пересборки - просто кладём файлы в эту папку.
if exist "%ASSETS_DIR%" xcopy "%ASSETS_DIR%" "%DIST_DIR%\assets\" /E /I /Y /Q >nul

set "BYTES=0"
for %%f in ("%DIST_DIR%\%APP_NAME%.exe") do set "BYTES=%%~zf"
set /a "SIZE_MB=!BYTES! / 1048576"

echo.
echo [5/5] Готово!
echo ============================================================
echo   Файлы:
echo     %DIST_DIR%\%APP_NAME%.exe
echo     %DIST_DIR%\assets\        (ассеты рядом с exe)
echo     %APP_NAME%.exe           (копия в корне проекта)
echo.
echo   Размер exe: !SIZE_MB! МБ
echo.
echo   Как добавить новых боссов без пересборки:
echo     положите PNG в папку assets\boss рядом с exe.
echo     Имя файла станет именем босса (например dragon_lord.png -> "dragon lord").
echo   Фон меню: один файл в assets\menu (png или jpg).
echo   Музыка: assets\music\menu.mp3, shop.mp3, game.mp3.
echo.
echo   Если что-то не работает, уберите --windowed в build.bat,
echo   чтобы видеть ошибки в консоли.
echo ============================================================
echo.

if not "%~1"=="nopause" pause
if not "%OLD_CP%"=="" chcp %OLD_CP% >nul
endlocal

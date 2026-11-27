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
set "SCRIPT=1.py"
set "BUILD_DIR=build"
set "DIST_DIR=dist"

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
echo [1/4] Python: %PYVER%

rem ---------------- 2. PyInstaller ----------------
%PYEXE% -m pip --version >nul 2>&1
if errorlevel 1 (
    echo [ОШИБКА] pip не найден. Переустановите Python с pip.
    if not "%~1"=="nopause" pause
    exit /b 1
)

%PYEXE% -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo [2/4] Ставлю PyInstaller, это займёт минуту...
    %PYEXE% -m pip install --upgrade pyinstaller
    if errorlevel 1 (
        echo [ОШИБКА] Не удалось установить PyInstaller.
        if not "%~1"=="nopause" pause
        exit /b 1
    )
) else (
    echo [2/4] PyInstaller уже установлен.
)

rem ---------------- 3. Собираем exe ----------------
rem Пути задаём абсолютными: при указании --specpath относительные
rem пути ищутся рядом со .spec, а не в корне проекта.
set "ASSETS_DIR=%CD%\assets"
set "ICON_ARG="

if exist "%ASSETS_DIR%\icon.ico" set "ICON_ARG=--icon %ASSETS_DIR%\icon.ico"

echo [3/4] Собираю %APP_NAME%.exe, это может занять пару минут...
echo.

%PYEXE% -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --windowed ^
    --name "%APP_NAME%" ^
    --add-data "%ASSETS_DIR%;assets" ^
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

rem ---------------- 4. Копируем exe в корень ----------------
copy /Y "%DIST_DIR%\%APP_NAME%.exe" "%~dp0%APP_NAME%.exe" >nul

set "BYTES=0"
for %%f in ("%DIST_DIR%\%APP_NAME%.exe") do set "BYTES=%%~zf"
set /a "SIZE_MB=!BYTES! / 1048576"

echo.
echo ============================================================
echo   Готово!
echo.
echo   Файлы:
echo     %DIST_DIR%\%APP_NAME%.exe
echo     %APP_NAME%.exe   (копия в корне проекта)
echo.
echo   Размер: !SIZE_MB! МБ
echo.
echo   Как пользоваться:
echo     - запустите %APP_NAME%.exe, играть можно сразу;
echo     - папку assets можно держать рядом с exe:
echo       картинки боссов и музыка будут браться из неё,
echo       так что новых боссов можно добавлять без пересборки;
echo     - если что-то пошло не так, удалите флаг --windowed
echo       из build.bat, чтобы видеть ошибки в консоли.
echo ============================================================
echo.

if not "%~1"=="nopause" pause
if not "%OLD_CP%"=="" chcp %OLD_CP% >nul
endlocal

@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if /I "%~1"=="android" goto android
where cmake >nul 2>&1
if errorlevel 1 (
    echo Install CMake and Visual Studio Build Tools with Desktop development with C++.
    exit /b 1
)
cmake -S . -B build-cpp -A x64
if errorlevel 1 exit /b 1
cmake --build build-cpp --config Release --parallel 1 -- /nodeReuse:false
if errorlevel 1 exit /b 1
ctest --test-dir build-cpp -C Release --output-on-failure
if errorlevel 1 exit /b 1
copy /y "build-cpp\Release\SpellcraftDiner.exe" "SpellcraftDiner.exe" >nul
if errorlevel 1 exit /b 1
if /I "%~1"=="windows" exit /b 0
:android
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0android\build-apk.ps1"
if errorlevel 1 exit /b 1
echo Build complete.
exit /b 0

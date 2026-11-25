@echo off
setlocal EnableExtensions
cd /d "%~dp0"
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
if not exist dist mkdir dist
copy /y "build-cpp\Release\SpellcraftDiner.exe" "SpellcraftDiner.exe" >nul
if errorlevel 1 exit /b 1
copy /y "build-cpp\Release\SpellcraftDiner.exe" "dist\SpellcraftDiner.exe" >nul
if errorlevel 1 exit /b 1
robocopy assets dist\assets /E /XF *.py *.pyc /XD __pycache__ /NFL /NDL /NJH /NJS /NP
if errorlevel 8 exit /b 1
echo Build complete. Launch SpellcraftDiner.exe.
exit /b 0

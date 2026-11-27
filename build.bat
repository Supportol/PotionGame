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
copy /y "build-cpp\Release\SpellcraftDiner.exe" "SpellcraftDiner.exe" >nul
if errorlevel 1 exit /b 1
echo Build complete. Share SpellcraftDiner.exe.
exit /b 0

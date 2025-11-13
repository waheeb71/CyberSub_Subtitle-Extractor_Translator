@echo off
REM ===================================================
REM    Optimized Build with Reduced Size
REM ===================================================
chcp 65001 > nul
title CyberSub - Optimized Build

echo.
echo ╔═══════════════════════════════════════════════════╗
echo ║      Optimized Build for CyberSub (Smaller Size) ║
echo ╚═══════════════════════════════════════════════════╝
echo.

echo ▶️  Cleaning previous builds...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo.
echo ▶️  Starting optimized build...
echo    - Excluding unnecessary libraries
echo    - Enabling UPX compression
echo.

pyinstaller ^ 
    --name=CyberSub ^ 
    --windowed ^ 
    --onedir ^ 
    --icon=icon.ico ^ 
    --add-data="icon.ico;." ^ 
    --add-data="bin;bin" ^ 
    --hidden-import=whisper ^ 
    --hidden-import=whisper.model ^ 
    --hidden-import=torch ^ 
    --hidden-import=PyQt5 ^ 
    --hidden-import=deep_translator ^ 
    --exclude-module=matplotlib ^ 
    --exclude-module=pandas ^ 
    --exclude-module=PIL ^ 
    --exclude-module=tkinter ^ 
    --exclude-module=IPython ^ 
    --exclude-module=jupyter ^ 
    --exclude-module=notebook ^ 
    --exclude-module=setuptools ^ 
    --exclude-module=distutils ^ 
    --exclude-module=pytest ^ 
    --exclude-module=test ^ 
    --strip ^ 
    --upx-dir=upx ^ 
    --clean ^ 
    --noconfirm ^ 
    cybersub.py

if %errorlevel% equ 0 (
    echo.
    echo ✅ Optimized build succeeded!
    echo.
    
    REM Calculate size
    for /f "tokens=3" %%a in ('dir "dist\CyberSub" ^| find "bytes"') do set size=%%a
    echo 📊 Total size: %size% bytes
    echo.
    
    start explorer "dist\CyberSub"
) else (
    echo ❌ Build failed!
)

pause

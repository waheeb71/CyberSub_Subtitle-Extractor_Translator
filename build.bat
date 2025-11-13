@echo off
REM ===================================================
REM    CyberSub - Professional Build Script
REM ===================================================
chcp 65001 > nul
title CyberSub Builder

echo.
echo ╔═══════════════════════════════════════════════════╗
echo ║       CyberSub - Professional Build Tool          ║
echo ╚═══════════════════════════════════════════════════╝
echo.

REM 
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Error: Python is not installed!
    echo Please install Python 3.8 or higher
    pause
    exit /b 1
)

echo ✅ Python found
echo.

REM Install/Update PyInstaller
echo ▶ Installing PyInstaller...
pip install --upgrade pyinstaller

REM Install required libraries
echo.
echo ▶  Installing required libraries...
pip install --upgrade PyQt5 openai-whisper deep-translator torch torchaudio

echo.
echo ▶  Cleaning previous build files...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist __pycache__ rmdir /s /q __pycache__

echo.
echo ╔═══════════════════════════════════════════════════╗
echo ║            🔨 Starting the build process...      ║
echo ╚═══════════════════════════════════════════════════╝
echo.

REM Build using spec file
pyinstaller cybersub.spec --clean --noconfirm

if %errorlevel% equ 0 (
    echo.
    echo ╔═══════════════════════════════════════════════════╗
    echo ║        ✅ Build completed successfully!           ║
    echo ╚═══════════════════════════════════════════════════╝
    echo.
    echo 📁 Executable is located at: dist\CyberSub\
    echo.
    echo 💡 Tips:
    echo    - You can run CyberSub.exe directly
    echo    - Copy the entire CyberSub folder for distribution
    echo    - Make sure ffmpeg exists in the bin folder
    echo.
    
    REM Open the folder
    start explorer "dist\CyberSub"
) else (
    echo.
    echo ╔═══════════════════════════════════════════════════╗
    echo ║        ❌ Build failed!                           ║
    echo ╚═══════════════════════════════════════════════════╝
    echo.
    echo Please check the errors above
)

echo.
pause

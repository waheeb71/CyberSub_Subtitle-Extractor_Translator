@echo off
REM ===================================================
REM    Build Test Before Publishing
REM ===================================================
chcp 65001 > nul
title CyberSub - Build Test
echo.
echo ╔═══════════════════════════════════════════════════╗
echo ║           Build Test - CyberSub                   ║
echo ╚═══════════════════════════════════════════════════╝
echo.

echo [1/5] Checking Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python is not installed!
    goto :error
) else (
    echo ✅ Python found
)

echo.
echo [2/5] Checking required files...

if not exist cybersub.py (
    echo ❌ cybersub.py file not found!
    goto :error
) else (
    echo ✅ cybersub.py
)

if not exist cybersub.spec (
    echo ⚠️  cybersub.spec not found - direct build will be used
) else (
    echo ✅ cybersub.spec
)

if not exist icon.ico (
    echo ⚠️  icon.ico not found - no icon will be used
) else (
    echo ✅ icon.ico
)

if not exist bin\ffmpeg.exe (
    echo ⚠️  ffmpeg.exe not found - the program will run without it
) else (
    echo ✅ bin\ffmpeg.exe
)

echo.
echo [3/5] Checking libraries...
python -c "import PyQt5" 2>nul
if %errorlevel% neq 0 (
    echo ❌ PyQt5 not installed
    goto :error
) else (
    echo ✅ PyQt5
)

python -c "import whisper" 2>nul
if %errorlevel% neq 0 (
    echo ❌ whisper not installed
    goto :error
) else (
    echo ✅ whisper
)

python -c "import torch" 2>nul
if %errorlevel% neq 0 (
    echo ❌ torch not installed
    goto :error
) else (
    echo ✅ torch
)

python -c "import deep_translator" 2>nul
if %errorlevel% neq 0 (
    echo ❌ deep_translator not installed
    goto :error
) else (
    echo ✅ deep_translator
)

echo.
echo [4/5] Checking PyInstaller...
pyinstaller --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ PyInstaller not installed
    echo ▶️  Installing...
    pip install pyinstaller
) else (
    echo ✅ PyInstaller found
)

echo.
echo [5/5] Checking available disk space...
for /f "tokens=3" %%a in ('dir /-c ^| find "bytes free"') do set free=%%a
echo 💾 Available space: %free% bytes

echo.
echo ╔═══════════════════════════════════════════════════╗
echo ║        ✅ Ready to build!                         ║
echo ╚═══════════════════════════════════════════════════╝
echo.
echo Choose build method:
echo   1. Build using spec file (recommended)
echo   2. Direct build
echo   3. Optimized build (smaller size)
echo   4. Cancel
echo.

choice /c 1234 /n /m "Your choice: "

if errorlevel 4 goto :end
if errorlevel 3 goto :optimized
if errorlevel 2 goto :direct
if errorlevel 1 goto :spec

:spec
echo.
echo ▶️  Building using spec file...
call build.bat
goto :end

:direct
echo.
echo ▶️  Direct build...
call build_direct.bat
goto :end

:optimized
echo.
echo ▶️  Optimized build...
call build_optimized.bat
goto :end

:error
echo.
echo ╔═══════════════════════════════════════════════════╗
echo ║        ❌ Test failed!                             ║
echo ╚═══════════════════════════════════════════════════╝
echo.
echo Please fix the above errors before building
echo.
pause
exit /b 1

:end
echo.
pause

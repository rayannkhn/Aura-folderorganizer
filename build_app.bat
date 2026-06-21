@echo off
echo 🚀 Starting build process for AI File Organizer (Windows)...

:: 1. Install PyInstaller if not present
pip install pyinstaller

:: 2. Run PyInstaller
:: --onefile: Bundles everything into a single executable
:: --windowed: Prevents a terminal from opening
:: --name: The name of the resulting executable
:: --collect-all: Ensures all sub-modules are included

pyinstaller --onefile --windowed ^
    --name "AI_File_Organizer" ^
    --hidden-import PyQt5.sip ^
    --collect-all qtawesome ^
    --collect-all matplotlib ^
    main.py

echo.
echo ✅ Build Complete!
echo 📍 Your standalone executable is located in the 'dist' folder.
echo    File: dist\AI_File_Organizer.exe
pause

#!/bin/bash

# AI File Organizer Build Script
# This script bundles the application into a standalone executable using PyInstaller.

echo "🚀 Starting build process for AI File Organizer..."

# 1. Install PyInstaller if not present
python3 -m pip install pyinstaller --break-system-packages

# 2. Run PyInstaller
python3 -m PyInstaller --onefile --windowed \
    --name "AI_File_Organizer" \
    --hidden-import PyQt5.sip \
    --collect-all qtawesome \
    --collect-all matplotlib \
    main.py

echo ""
echo "✅ Build Complete!"
echo "📍 Your standalone executable is located in the 'dist' folder."
echo "   File: dist/AI_File_Organizer"

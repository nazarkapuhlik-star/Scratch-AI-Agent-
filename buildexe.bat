
@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo === Vibe Coder Builder ===
echo.

python --version
if errorlevel 1 goto error

python -m pip install --upgrade pip
python -m pip install --upgrade pyinstaller

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

python -m PyInstaller --noconfirm --clean --onedir --windowed --name VibeCoder --collect-all customtkinter --collect-all PIL --add-data "scratch_blocks_dataset.json;." vibe_coder_plus.py

if errorlevel 1 goto error

echo.
echo BUILD SUCCESS!
echo EXE: dist\VibeCoder\VibeCoder.exe
pause
exit /b 0

:error
echo.
echo BUILD FAILED!
pause
exit /b 1

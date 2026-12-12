@echo off
setlocal
cd /d "%~dp0"

echo [1/5] Checking Python...
py -3.11 --version >nul 2>nul
if errorlevel 1 (
  echo Python 3.11 launcher not found. Install Python 3.11 and enable the py launcher.
  goto fail
)

echo [2/5] Installing/updating dependencies...
py -3.11 -m pip install --upgrade pip
if errorlevel 1 goto fail
py -3.11 -m pip install -r requirements.txt
if errorlevel 1 goto fail

echo [3/5] Building Vibe Coder...
py -3.11 -m PyInstaller --noconfirm --clean --onedir --windowed --name VibeCoder ^
  --collect-all customtkinter ^
  --collect-all PIL ^
  --hidden-import keyboard ^
  --hidden-import faster_whisper ^
  --add-data "scratch_blocks_dataset.json;." ^
  vibe_coder_plus.py
if errorlevel 1 goto fail

echo [4/5] Preparing optional Scratch VM validation...
copy /Y package.json "dist\VibeCoder\package.json" >nul
where node >nul 2>nul
if errorlevel 1 (
  echo Node.js not found. The app works; Scratch VM validation will be skipped.
) else (
  pushd "dist\VibeCoder"
  call npm install --omit=dev --no-audit --no-fund
  set NPM_RESULT=%ERRORLEVEL%
  popd
  if not "%NPM_RESULT%"=="0" echo Warning: npm install failed. Scratch VM validation may be skipped.
)

echo [5/5] Build finished.
echo EXE: %CD%\dist\VibeCoder\VibeCoder.exe
echo Copy the complete dist\VibeCoder folder when distributing.
pause
exit /b 0

:fail
echo Build failed. Review the error messages above.
pause
exit /b 1

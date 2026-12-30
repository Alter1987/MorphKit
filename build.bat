@echo off
REM ============================================================
REM  FreeConverter - one-click build script (Windows)
REM  Produces:  dist\FreeConverter.exe   (a single standalone file)
REM ============================================================
setlocal

echo.
echo === [1/4] Creating a clean virtual environment ===
python -m venv build-venv
if errorlevel 1 (
    echo ERROR: Could not create venv. Is Python installed and on PATH?
    pause
    exit /b 1
)
call build-venv\Scripts\activate.bat

echo.
echo === [2/4] Installing dependencies ===
python -m pip install --upgrade pip
pip install -r requirements.txt pyinstaller
if errorlevel 1 (
    echo ERROR: Dependency install failed.
    pause
    exit /b 1
)

echo.
echo === [3/4] Building the EXE (this can take a couple of minutes) ===
pyinstaller --noconfirm --onefile --windowed --name FreeConverter ^
  --collect-all customtkinter ^
  --collect-all imageio_ffmpeg ^
  --collect-all pillow_heif ^
  app.py
if errorlevel 1 (
    echo ERROR: PyInstaller build failed.
    pause
    exit /b 1
)

echo.
echo === [4/4] Done! ===
echo Your app is here:  dist\FreeConverter.exe
echo You can copy that single file anywhere and double-click to run it.
echo.
pause

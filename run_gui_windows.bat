@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Virtual environment belum ada. Jalankan setup_windows.bat terlebih dahulu.
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"
start "Adaptive GA-ANFIS GUI" http://127.0.0.1:8765
python app.py
pause

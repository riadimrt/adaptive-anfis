@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Jalankan setup_windows.bat terlebih dahulu.
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"
python -m src.cli --preset demo --out results\demo
python -m src.article_package --results results\demo --out article_artifacts\demo
pause

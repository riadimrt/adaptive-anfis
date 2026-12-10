@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Jalankan setup_windows.bat terlebih dahulu.
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"
echo Eksperimen riset penuh dapat memerlukan waktu cukup lama.
python -m src.cli --preset research --out results\research_run
python -m src.article_package --results results\research_run --out article_artifacts\research_run
pause

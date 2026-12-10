@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Jalankan setup_windows.bat terlebih dahulu.
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"
python -m src.cli --preset demo --out results\smoke_test
python -m src.article_analysis --results results\smoke_test --out article_artifacts\smoke_test
python -m src.article_package --results results\smoke_test --out article_artifacts\smoke_test
pause

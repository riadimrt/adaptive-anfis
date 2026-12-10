@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Jalankan setup_windows.bat terlebih dahulu.
  pause
  exit /b 1
)
if not exist "results\research_run\metrics_long.csv" (
  echo results\research_run belum ada. Jalankan run_research_windows.bat terlebih dahulu.
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"
python -m src.article_analysis --results results\research_run --out article_artifacts\research_run
python -m src.article_package --results results\research_run --out article_artifacts\research_run
pause

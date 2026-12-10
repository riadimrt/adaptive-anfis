@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Jalankan setup_windows.bat terlebih dahulu.
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"
if exist "results\research_run" rmdir /s /q "results\research_run"
if exist "article_artifacts\research_run" rmdir /s /q "article_artifacts\research_run"
python -m src.pipeline --profile main --out results\research_run
python -m src.article_analysis --results results\research_run --out article_artifacts\research_run
python -m src.article_package --results results\research_run --out article_artifacts\research_run
echo MAIN BENCHMARK SELESAI.
pause

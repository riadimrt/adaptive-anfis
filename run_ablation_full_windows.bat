@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Jalankan setup_windows.bat terlebih dahulu.
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"
if exist "results\ablation" rmdir /s /q "results\ablation"
python -m src.ablation --out results\ablation --n 300 --periods 12 --reps 10 --population 24 --generations 30
echo ABLATION FULL SELESAI.
pause

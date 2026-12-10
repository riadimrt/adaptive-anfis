@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Jalankan setup_windows.bat terlebih dahulu.
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"
echo Menjalankan ablation: 2 vs 3 membership function dan fitness variants.
python -m src.ablation --out results\ablation --n 200 --periods 12 --reps 3 --population 12 --generations 15
pause

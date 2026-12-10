@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Jalankan setup_windows.bat terlebih dahulu.
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"
if exist "results\sudden_shift_targeted" rmdir /s /q "results\sudden_shift_targeted"
if exist "article_artifacts\sudden_shift_targeted" rmdir /s /q "article_artifacts\sudden_shift_targeted"
python -m src.pipeline --profile sudden_targeted --out results\sudden_shift_targeted
python -m src.article_analysis --results results\sudden_shift_targeted --out article_artifacts\sudden_shift_targeted
python -m src.article_package --results results\sudden_shift_targeted --out article_artifacts\sudden_shift_targeted
echo TARGETED SUDDEN SHIFT SELESAI.
pause

@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Jalankan setup_windows.bat terlebih dahulu.
  pause
  exit /b 1
)
echo =====================================================
echo PIPELINE FINAL ARTIKEL Q3
 echo =====================================================
echo Tahap 1/3: main benchmark 300 x 12 x 10
call run_main_q3_windows.bat
if errorlevel 1 exit /b 1
echo Tahap 2/3: targeted sudden shift 300 x 20 x 10
call run_sudden_targeted_windows.bat
if errorlevel 1 exit /b 1
echo Tahap 3/3: ablation formal 10 replikasi
call run_ablation_full_windows.bat
if errorlevel 1 exit /b 1
echo =====================================================
echo SEMUA EKSPERIMEN FINAL SELESAI
 echo results\research_run
 echo results\sudden_shift_targeted
 echo results\ablation
 echo article_artifacts\research_run
 echo article_artifacts\sudden_shift_targeted
pause

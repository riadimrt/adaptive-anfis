@echo off
setlocal
cd /d "%~dp0"
set "PYTHON_CMD="
where py >nul 2>nul
if %errorlevel%==0 set "PYTHON_CMD=py"
if not defined PYTHON_CMD (
  where python >nul 2>nul
  if %errorlevel%==0 set "PYTHON_CMD=python"
)
if not defined PYTHON_CMD (
  echo [ERROR] Python belum terpasang atau belum masuk PATH.
  echo Instal Python 3.11 atau 3.12 dari https://www.python.org/downloads/windows/
  echo Saat instalasi, centang: Add python.exe to PATH
  pause
  exit /b 1
)
echo Menggunakan: %PYTHON_CMD%
if not exist ".venv\Scripts\python.exe" (
  echo Membuat virtual environment...
  %PYTHON_CMD% -m venv .venv
  if errorlevel 1 goto :error
)
call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 goto :error
echo.
echo SETUP SELESAI.
echo Jalankan run_gui_windows.bat untuk membuka GUI.
pause
exit /b 0
:error
echo SETUP GAGAL. Lihat pesan di atas.
pause
exit /b 1

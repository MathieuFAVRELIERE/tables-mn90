@echo off
REM Lanceur Windows de l appli Tables MN90 : double-clic
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
  echo Python n est pas installe. Installe-le depuis https://www.python.org/downloads/
  echo Pense a cocher "Add python.exe to PATH".
  pause
  exit /b 1
)

REM 1re fois : creer un environnement Python et installer Flask et pandas
if not exist ".venv" (
  echo Premiere installation, 1 a 2 minutes...
  py -m venv .venv
  .venv\Scripts\python -m pip install --upgrade pip
  .venv\Scripts\python -m pip install -r requirements.txt
  if errorlevel 1 (
    rmdir /s /q .venv
    echo Erreur d installation. Verifie ta connexion internet et relance.
    pause
    exit /b 1
  )
)

REM Ouvrir le navigateur dans 4 secondes, le temps que le serveur demarre
start "" cmd /c "timeout /t 4 >nul & start http://127.0.0.1:5001"

echo.
echo L appli tourne : http://127.0.0.1:5001
echo Pour l arreter : ferme cette fenetre.
.venv\Scripts\python app.py
pause

@echo off
chcp 65001 >nul
REM Carnet de terrain : génère le carnet de la balade d'exemple (Windows)
REM Prérequis : Ollama (https://ollama.com). S'il n'y a pas de Python 3.11, uv en télécharge un.
cd /d "%~dp0"
where ollama >nul 2>nul || (echo Installe d'abord Ollama : https://ollama.com & goto echec)
ollama pull ministral-3:8b || goto echec
if exist .venv\installation-ok goto lancer
if exist .venv\Scripts\python.exe goto installer
py -3.11 -m venv .venv 2>nul && goto installer
echo Python 3.11 introuvable : je le télécharge avec uv.
where uv >nul 2>nul || powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
uv venv --seed --python 3.11 .venv || goto echec
:installer
call .venv\Scripts\activate
python -m pip install --upgrade pip
where nvidia-smi >nul 2>nul && pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
pip install -r requirements.txt || goto echec
echo ok> .venv\installation-ok
:lancer
call .venv\Scripts\activate
REM installation faite avant la lecture à voix haute : il lui manque Pocket TTS et Whisper
python -c "import pocket_tts, faster_whisper" 2>nul || pip install pocket-tts faster-whisper
REM lancer-appli.bat passe par ici : même installation, puis l'appli dans le navigateur
if /i "%~1"=="appli" goto appli
python -m carnet demo\balade-fontainebleau --sortie sortie --lieu "Forêt de Fontainebleau" --llm ollama:ministral-3:8b --sans-questions --pdf || goto echec
start "" sortie\carnet.html
exit /b 0
:appli
python -m carnet.appli || goto echec
exit /b 0
:echec
echo.
echo Quelque chose a échoué : lis les messages ci-dessus.
pause
exit /b 1

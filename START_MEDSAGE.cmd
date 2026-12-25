@echo off
setlocal
cd /d "%~dp0"
set "PY=%USERPROFILE%\anaconda3\envs\MedSage\python.exe"
set "OLLAMA=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
if not exist "%PY%" (
  echo MedSage Conda environment not found. Open Anaconda Prompt and create it with:
  echo conda create -n MedSage python=3.11 -y
  pause
  exit /b 1
)
if not exist "%OLLAMA%" (
  echo Ollama not found at the expected install location. Start Ollama manually before continuing.
) else (
  start "Ollama server" /min "%OLLAMA%" serve
)
"%PY%" -c "import fastapi, uvicorn, pymupdf, langgraph, httpx, dotenv, multipart" >nul 2>&1
if errorlevel 1 (
  "%PY%" -m pip install -r requirements.txt
  if errorlevel 1 (
    pause
    exit /b 1
  )
)
start "" "http://127.0.0.1:8000"
"%PY%" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
pause

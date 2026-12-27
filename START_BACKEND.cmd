@echo off
cd /d "%~dp0"
echo ========================================
echo Twiggy Genie - Backend
echo Project: %CD%
echo ========================================
if not exist ".env" (
  echo WARNING: .env file not found in this project root.
  echo Copy .env.example to .env and add your LLM_API_KEY.
  echo The app will start in limited fallback mode.
  pause
)
if not exist ".venv\Scripts\python.exe" python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r backend\requirements.txt
if errorlevel 1 (echo Backend dependencies failed to install.& pause & exit /b 1)
python backend\scripts\import_dataset.py
if errorlevel 1 (echo Dataset import failed.& pause & exit /b 1)
echo.
echo LLM configuration status will be available at http://127.0.0.1:8000/api/agent/status
echo API docs: http://127.0.0.1:8000/docs
echo Keep this window open.
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
pause

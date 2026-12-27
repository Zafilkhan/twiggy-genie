@echo off
cd /d "%~dp0"
echo ========================================
echo Twiggy Genie - MCP Server
echo ========================================
if not exist ".venv\Scripts\python.exe" (
  echo Run START_BACKEND.cmd once first to create the shared environment.
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
python -m pip install -r mcp_server\requirements.txt
if errorlevel 1 (echo MCP dependencies failed to install.& pause & exit /b 1)
set COMMERCE_API_URL=http://127.0.0.1:8000
set MCP_PORT=8001
echo MCP endpoint: http://127.0.0.1:8001/mcp
echo Keep this window open.
python mcp_server\server.py
pause

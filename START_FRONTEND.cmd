@echo off
cd /d "%~dp0genie"
echo ========================================
echo Twiggy Genie - Frontend
echo ========================================
where node >nul 2>nul || (echo Node.js is not installed. Install Node.js from https://nodejs.org/ & pause & exit /b 1)
where npm >nul 2>nul || (echo npm is not available. Reopen CMD after installing Node.js.& pause & exit /b 1)
if not exist "node_modules" npm install
if errorlevel 1 (echo Frontend dependencies failed to install.& pause & exit /b 1)
echo Frontend URL: http://localhost:5173
echo Keep this window open.
npm run dev
pause

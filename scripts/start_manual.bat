@echo off
echo ========================================
echo   AI News Publisher - Manual Input Mode
echo ========================================
echo.

cd /d "%~dp0\.."

echo [1/3] Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo Error: Failed to activate virtual environment
    pause
    exit /b 1
)
echo      Virtual environment activated
echo.

echo [2/3] Checking config files...
if not exist "config.yaml" (
    echo Warning: config.yaml not found
)
if not exist ".env" (
    echo Warning: .env not found, please create and configure
)
echo.

echo [3/3] Starting manual input mode...
echo You will be prompted to enter topic/URL/article content
echo.
python main.py --fetcher user_shell_input

if errorlevel 1 (
    echo.
    echo Program exited with error code: %errorlevel%
    pause
)

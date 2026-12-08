@echo off
setlocal
cd /d "%~dp0"

if not exist .venv\Scripts\python.exe (
    where py >nul 2>nul
    if %errorlevel%==0 (
        py -m venv .venv
    ) else (
        python -m venv .venv
    )
)

if not exist .venv\Scripts\python.exe (
    echo Could not create the virtual environment. Check your Python installation.
    pause
    exit /b 1
)

.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
    echo Dependency installation failed. Check your internet connection and Python installation.
    pause
    exit /b 1
)

.venv\Scripts\python.exe seed_database.py
.venv\Scripts\python.exe app.py
pause

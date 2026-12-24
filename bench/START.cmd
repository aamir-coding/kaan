@echo off
setlocal
cd /d "%~dp0.."
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" bench\app.py
) else (
  python bench\app.py
)
if errorlevel 1 echo See bench\README.md for the Python environment setup.
pause

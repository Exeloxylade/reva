@echo off
if exist "%~dp0.venv\Scripts\python.exe" (
  "%~dp0.venv\Scripts\python.exe" "%~dp0reva.py" %*
) else (
  python "%~dp0reva.py" %*
)

@echo off
setlocal
cd /d "%~dp0"
set "OMP_NUM_THREADS=2"
set "OPENBLAS_NUM_THREADS=1"
if exist ".venv\Scripts\python.exe" goto check
where py >nul 2>nul
if errorlevel 1 goto fallback
py -3.12 -m venv .venv
if not errorlevel 1 goto check
py -3.11 -m venv .venv
if not errorlevel 1 goto check
:fallback
python -m venv .venv
if errorlevel 1 goto problem
:check
if exist ".venv\ready-1" goto launch
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto problem
echo ready>".venv\ready-1"
:launch
".venv\Scripts\python.exe" server.py
if errorlevel 1 goto problem
exit /b 0
:problem
echo RollCall could not start. Check the message above and START-HERE.md.
pause
exit /b 1

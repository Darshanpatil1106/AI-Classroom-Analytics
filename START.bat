
@echo off
title AI Classroom Analytics
cd /d "%~dp0"

echo Starting AI Classroom Analytics...
echo Please wait...

"%~dp0venv\Scripts\python.exe" -m streamlit run "%~dp0dashboard.py" --server.address 127.0.0.1 --server.port 0

pause

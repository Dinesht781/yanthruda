@echo off
echo ===================================================
echo  Starting Yanthruda AI Chat Application (FastAPI + MCP)
echo ===================================================
cd /d "%~dp0"
call venv\Scripts\activate.bat
python run.py
pause


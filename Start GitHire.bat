@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (python application\start.py) else (py application\start.py)
if errorlevel 1 pause

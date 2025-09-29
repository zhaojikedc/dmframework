@echo off
title sqlGenTool Vector Enhanced
chcp 65001 >nul 2>&1
set PYTHONIOENCODING=utf-8
echo Starting sqlGenTool Vector Enhanced...
echo Access URL: http://localhost:8501
echo.
python start.py web
pause
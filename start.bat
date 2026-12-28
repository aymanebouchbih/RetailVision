@echo off
cd /d "%~dp0"
if not exist .env python setup_env.py
docker compose up --build -d
if errorlevel 1 pause


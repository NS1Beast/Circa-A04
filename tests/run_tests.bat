@echo off
cd /d "%~dp0.."
python -m pytest -v %*
exit /b %errorlevel%

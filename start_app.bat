@echo off
rem Double click on this file to open the app. Close its window to stop it.
title Opportunity radar
cd /d "%~dp0"
if not exist app.py goto zip

rem 1. Look for Python
set PYTHON=py
where py >nul 2>nul
if errorlevel 1 set PYTHON=python
%PYTHON% -c "import sys; sys.exit(sys.version_info < (3, 12))"
if errorlevel 1 goto python

rem 2. The first time, install the libraries of requirements.txt
%PYTHON% -c "import importlib.metadata as m; [m.version(p) for p in ('feedparser', 'requests', 'google-genai', 'pydantic', 'pypdf')]" >nul 2>nul
if not errorlevel 1 goto start
echo Installing the libraries. This happens only the first time and can take some minutes...
%PYTHON% -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto libraries

:start
%PYTHON% app.py
if errorlevel 1 pause
exit /b

:zip
echo Extract all the files of the ZIP first: right click on the ZIP, "Extract All".
pause
exit /b

:python
echo.
echo This app needs Python 3.12 or newer. Install it from https://www.python.org/downloads/
echo Then open this file again.
pause
exit /b

:libraries
echo.
echo The libraries could not be installed. Check your internet connection and open this file again.
pause
exit /b

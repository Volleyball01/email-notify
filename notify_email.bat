@echo off
chcp 65001 >nul
setlocal
set SCRIPT_DIR=%~dp0
REM Forward all CLI flags, including --markdown, to send_mail.py.

where py >nul 2>nul
if not errorlevel 1 (
    py -3 "%SCRIPT_DIR%send_mail.py" %*
    goto after_python
)

where python >nul 2>nul
if not errorlevel 1 (
    python "%SCRIPT_DIR%send_mail.py" %*
    goto after_python
)

if exist "C:\Program Files\QGIS 3.40.11\apps\Python312\python.exe" (
    if exist "%APPDATA%\Python\Python312\site-packages" (
        set "PYTHONPATH=%APPDATA%\Python\Python312\site-packages;%PYTHONPATH%"
    )
    "C:\Program Files\QGIS 3.40.11\apps\Python312\python.exe" "%SCRIPT_DIR%send_mail.py" %*
    goto after_python
)

:python_not_found
echo [ERROR] Python not found. Please install Python or make py/python available in PATH.
exit /b 9009

:after_python
set EXIT_CODE=%errorlevel%
if not "%EXIT_CODE%"=="0" (
    echo [ERROR] Email sending failed with code %EXIT_CODE%.
    exit /b %EXIT_CODE%
)

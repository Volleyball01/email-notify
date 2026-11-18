@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

py "%~dp0..\send_mail.py" --subject "HanaAgent email test" --body "If you receive this email, send_mail.py is configured successfully."

pause

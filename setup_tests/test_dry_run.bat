@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

py "%~dp0..\send_mail.py" --dry-run --subject "email-notify dry run" --body "This is only a configuration check. No email will be sent."

pause

@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

py -3 "%~dp0send_mail.py" --dry-run --subject "HanaAgent dry run" --body "This is only a configuration check. No email will be sent."

pause

# Email notify PowerShell wrapper — handles argument passing more reliably than %* in .bat
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$PassThruArgs
)

$scriptDir = Split-Path $MyInvocation.MyCommand.Path -Parent
$pythonScript = Join-Path $scriptDir "send_mail.py"

& python $pythonScript $PassThruArgs
exit $LASTEXITCODE

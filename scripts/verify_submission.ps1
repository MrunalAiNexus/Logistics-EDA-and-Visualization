[CmdletBinding()]
param([switch]$ConvertWord)

$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent
$python = Join-Path $project '.venv\Scripts\python.exe'
function Invoke-ProjectPython {
    & $python @args
    if ($LASTEXITCODE -ne 0) { throw "Python exited with code $LASTEXITCODE." }
}

Push-Location $project
try {
    Invoke-ProjectPython -m pip check
    Invoke-ProjectPython main.py
    $week2Temp = ".pytest-week2-$([guid]::NewGuid().ToString('N'))"
    Invoke-ProjectPython -m pytest -q tests --basetemp $week2Temp --junitxml outputs/metrics/pytest.xml
    Invoke-ProjectPython scripts/execute_notebook.py
    Invoke-ProjectPython scripts/repeat.py
    Invoke-ProjectPython scripts/audit.py
    Invoke-ProjectPython main.py --stage report
    if ($ConvertWord) { & (Join-Path $PSScriptRoot 'convert_word.ps1') }
} finally {
    Pop-Location
}

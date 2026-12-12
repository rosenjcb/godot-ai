# Shared by the PowerShell launchers in tools/ (Windows). Every tool is a Python script in tools/py/;
# tools/<name>.ps1 and tools/<name> (bash, macOS/Linux) only start it, with the same options.
# A launcher:   . "$PSScriptRoot/lib.ps1"; Invoke-ToolPy <name> $args
# The tools run in .venv (the project's own Python environment, git-ignored) with tools/requirements.txt
# installed: set up by tools/py/_venv.py on first use and whenever requirements.txt changes.
# $env:GODOT_AI_NO_VENV = 1 uses your Python as it is instead.

# Python 3.8 or newer: $env:PYTHON, else python, else python3, else the py launcher.
function Find-Python {
    $check = 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)'
    foreach ($c in @($env:PYTHON, 'python', 'python3') | Where-Object { $_ }) {
        if (Get-Command $c -ErrorAction SilentlyContinue) {
            & $c -c $check 2>$null | Out-Null
            if ($LASTEXITCODE -eq 0) { return , @($c) }
        }
    }
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3 -c $check 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { return , @('py', '-3') }
    }
    Write-Error 'The tools need Python 3.8 or newer: winget install Python.Python.3.12 (or set $env:PYTHON).' -ErrorAction Continue
    exit 1
}

# .venv's Python when it is set up and current, else set it up with any Python 3.8+.
function Get-ToolsPython {
    if ($env:GODOT_AI_NO_VENV) { return , (Find-Python) }
    $root = Split-Path -Parent $PSScriptRoot
    $req, $stamp = (Join-Path $PSScriptRoot 'requirements.txt'), (Join-Path $root '.venv/requirements.txt')
    foreach ($p in @((Join-Path $root '.venv/Scripts/python.exe'), (Join-Path $root '.venv/bin/python'))) {
        if ((Test-Path $p) -and (Test-Path $stamp) -and (Get-FileHash $req).Hash -eq (Get-FileHash $stamp).Hash) { return , @($p) }
    }
    $py = Find-Python
    $exe, $pre = $py[0], @($py | Select-Object -Skip 1)
    $venvPy = & $exe @pre (Join-Path $PSScriptRoot 'py/_venv.py')
    if ($LASTEXITCODE -ne 0 -or -not $venvPy) { exit 1 }
    return , @("$venvPy".Trim())
}

# Start tools/py/<tool>.py with the launcher's arguments, as text (so -Flag:$false and a,b lists survive).
function Invoke-ToolPy([string] $Tool, [object[]] $ToolArgs) {
    $py = Get-ToolsPython
    $argv = @(foreach ($a in $ToolArgs) { if ($a -is [array]) { $a | ForEach-Object { "$_" } } else { "$a" } })
    $exe, $pre = $py[0], @($py | Select-Object -Skip 1)
    & $exe @pre (Join-Path $PSScriptRoot "py/$Tool.py") @argv
    exit $LASTEXITCODE
}

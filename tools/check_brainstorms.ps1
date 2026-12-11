# Check that brainstorms embed every reference image (pre-commit).
# Windows launcher: the tool is tools/py/check_brainstorms.py (Python 3.8+); options: ./tools/check_brainstorms -Help
. "$PSScriptRoot/lib.ps1"; Invoke-ToolPy check_brainstorms $args

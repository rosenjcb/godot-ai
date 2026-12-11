# Build the web export and push it to itch.io.
# Windows launcher: the tool is tools/py/deploy_web.py (Python 3.8+); options: ./tools/deploy_web -Help
. "$PSScriptRoot/lib.ps1"; Invoke-ToolPy deploy_web $args

# Check that every spec lists the PixelLab assets its sources use (pre-commit).
# Windows launcher: the tool is tools/py/check_spec_assets.py (Python 3.8+); options: ./tools/check_spec_assets -Help
. "$PSScriptRoot/lib.ps1"; Invoke-ToolPy check_spec_assets $args

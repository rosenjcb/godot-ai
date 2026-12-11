# Pull props from props/pixellab.json into sheets, catalog and contact sheet.
# Windows launcher: the tool is tools/py/fetch_pixellab.py (Python 3.8+); options: ./tools/fetch_pixellab -Help
. "$PSScriptRoot/lib.ps1"; Invoke-ToolPy fetch_pixellab $args

# Internal: pack prop sheets and the contact sheet (fetch_pixellab calls it).
# Windows launcher: the tool is tools/py/pack_props.py (Python 3.8+); options: ./tools/pack_props -Help
. "$PSScriptRoot/lib.ps1"; Invoke-ToolPy pack_props $args

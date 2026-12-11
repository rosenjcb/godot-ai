# Run a level generator, tools/gen_<level>.py.
# Windows launcher: the tool is tools/py/gen.py (Python 3.8+); options: ./tools/gen -Help
. "$PSScriptRoot/lib.ps1"; Invoke-ToolPy gen $args

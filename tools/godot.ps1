# Print the Godot 4 executable the tools use.
# Windows launcher: the tool is tools/py/godot.py (Python 3.8+); options: ./tools/godot -Help
. "$PSScriptRoot/lib.ps1"; Invoke-ToolPy godot $args

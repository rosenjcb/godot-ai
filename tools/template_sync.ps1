# Sync this game with a newer godot-ai template release.
# Windows launcher: the tool is tools/py/template_sync.py (Python 3.8+); options: ./tools/template_sync -Help
. "$PSScriptRoot/lib.ps1"; Invoke-ToolPy template_sync $args

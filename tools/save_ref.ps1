# Save reference images (pasted screenshots, files) into a brainstorm's refs/ or the inbox art/refs/.
# Windows launcher: the tool is tools/py/save_ref.py (Python 3.8+); options: ./tools/save_ref -Help
. "$PSScriptRoot/lib.ps1"; Invoke-ToolPy save_ref $args

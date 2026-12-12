# Finish a frame from PixelLab detail passes: cut objects, apply passes, keep boxes, graft, split.
# Windows launcher: the tool is tools/py/detail_pass.py (Python 3.8+); options: ./tools/detail_pass -Help
. "$PSScriptRoot/lib.ps1"; Invoke-ToolPy detail_pass $args

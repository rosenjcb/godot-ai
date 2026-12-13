# Check that every PixelLab asset in the manifests belongs to this game (art/pixellab_project.json).
# Windows launcher: the tool is tools/py/check_pixellab_project.py (Python 3.8+); options: ./tools/check_pixellab_project -Help
. "$PSScriptRoot/lib.ps1"; Invoke-ToolPy check_pixellab_project $args

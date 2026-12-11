# Pull the PixelLab characters in anims/pixellab.json into anims/.
# Windows launcher: the tool is tools/py/fetch_character.py (Python 3.8+); options: ./tools/fetch_character -Help
. "$PSScriptRoot/lib.ps1"; Invoke-ToolPy fetch_character $args

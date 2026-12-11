# Build a character's sprite_frames.tres from its PNGs.
# Windows launcher: the tool is tools/py/build_spriteframes.py (Python 3.8+); options: ./tools/build_spriteframes -Help
. "$PSScriptRoot/lib.ps1"; Invoke-ToolPy build_spriteframes $args

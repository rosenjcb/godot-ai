# Internal: unpack a character ZIP into anims/ (fetch_character calls it).
# Windows launcher: the tool is tools/py/import_character.py (Python 3.8+); options: ./tools/import_character -Help
. "$PSScriptRoot/lib.ps1"; Invoke-ToolPy import_character $args

# Pull the PixelLab assets a spec lists in resource_ids.
# Windows launcher: the tool is tools/py/fetch_spec_assets.py (Python 3.8+); options: ./tools/fetch_spec_assets -Help
. "$PSScriptRoot/lib.ps1"; Invoke-ToolPy fetch_spec_assets $args

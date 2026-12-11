# Publish a template release (template maintainers only).
# Windows launcher: the tool is tools/py/template_release.py (Python 3.8+); options: ./tools/template_release -Help
. "$PSScriptRoot/lib.ps1"; Invoke-ToolPy template_release $args

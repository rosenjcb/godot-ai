# Run the Godot test suite headless.
# Windows launcher: the tool is tools/py/run_tests.py (Python 3.8+); options: ./tests/run_tests -Help
. "$PSScriptRoot/../tools/lib.ps1"; Invoke-ToolPy run_tests $args

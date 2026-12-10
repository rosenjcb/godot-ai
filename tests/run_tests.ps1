<#
.SYNOPSIS
  Run the Godot test suite headless.
.EXAMPLE
  ./tests/run_tests.ps1               # everything
  ./tests/run_tests.ps1 player        # only tests whose file/name/tag contains "player"
  ./tests/run_tests.ps1 TC-XXXX       # one spec test case
  ./tests/run_tests.ps1 -NoImport     # skip the import pass (no new art or class_name since the last run)
  $env:TEST_TIMES=1; ./tests/run_tests.ps1   # print every test's time
.NOTES
  --fixed-fps 60 makes every frame exactly 1/60 s of game time with no real-time sync, so
  `await wait(2.0)` simulates 2 s as fast as the CPU allows. See docs/testing.md.
#>
param([string] $Filter = '', [string] $Godot, [switch] $NoImport)
$ErrorActionPreference = 'Stop'
if (-not $Godot) { . (Join-Path $PSScriptRoot '../tools/godot.ps1'); $Godot = Resolve-Godot }
$project = Split-Path $PSScriptRoot -Parent
if (-not $NoImport) {
  & $Godot --headless --path $project --import 2>&1 | Out-Null   # register new classes/assets first
}
$godotArgs = @('--headless', '--fixed-fps', '60', '--path', $project, '--script', 'res://tests/run_tests.gd')
if ($Filter) { $godotArgs += @('--', $Filter) }
& $Godot @godotArgs 2>&1 | Where-Object { $_ -notmatch '^Godot Engine v' }
exit $LASTEXITCODE

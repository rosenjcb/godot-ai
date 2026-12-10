<#
.SYNOPSIS
  Render a mock-up (mockups/<name>.json) to mockups/<name>.png: pilot art at scale 1 with the real
  characters, seen through the game's camera. The pilot step of docs/pilot.spec.md.
.EXAMPLE
  ./tools/mockup.ps1 props_pilot
  ./tools/mockup.ps1 props_pilot -Out $env:TEMP\shot.png
#>
param(
    [Parameter(Mandatory)] [string] $Name,
    [string] $Out,
    [string] $Godot
)
$ErrorActionPreference = 'Stop'
if (-not $Godot) { . "$PSScriptRoot/godot.ps1"; $Godot = Resolve-Godot }
$project = Split-Path $PSScriptRoot -Parent
$layout = Join-Path $project "mockups/$Name.json"
if (-not (Test-Path $layout)) { throw "no layout $layout" }
if (-not $Out) { $Out = Join-Path $project "mockups/$Name.png" }
$size = (Get-Content $layout -Raw | ConvertFrom-Json).size
$res = if ($size) { "$($size[0])x$($size[1])" } else { '1600x900' }
& $Godot --headless --path $project --import 2>&1 | Out-Null          # register MockupBuilder and new sheets
& $Godot --path $project --resolution $res --script res://tools/mockup/mockup.gd -- $layout $Out 2>&1 |
    Where-Object { $_ -match 'mockup|ERROR|error' }
if (-not (Test-Path $Out)) { throw "mockup failed: no $Out" }

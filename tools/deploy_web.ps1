<#
.SYNOPSIS
  Build the game for the browser and publish it to itch.io.
.DESCRIPTION
  Only the web build is published, never the source. butler pushes
  build/web to the "html5" channel of $ItchGame (<user>/<game> on itch.io).

  Steps: run the tests (skip with -SkipTests), export the "Web" preset
  (export_presets.cfg) to build/web, push it with butler.

  Needs:
  - the Godot 4.7 web template: %APPDATA%\Godot\export_templates\4.7.stable\web_nothreads_release.zip
  - butler (%LOCALAPPDATA%\butler\butler.exe or on PATH), logged in once with `butler login`
    (or BUTLER_API_KEY set).
.EXAMPLE
  ./tools/deploy_web.ps1
  ./tools/deploy_web.ps1 -SkipTests
  ./tools/deploy_web.ps1 -NoPush      # build and run butler --dry-run, upload nothing
#>
param(
  [switch] $SkipTests,
  [switch] $NoPush,
  [string] $ItchGame = $env:ITCH_GAME,     # <user>/<game> on itch.io; or put it in .itch-game (one line)
  [string] $Godot
)
$ErrorActionPreference = 'Stop'
if (-not $Godot) { . "$PSScriptRoot/godot.ps1"; $Godot = Resolve-Godot }
$project = Split-Path $PSScriptRoot -Parent
$build = Join-Path $project 'build/web'
if (-not $ItchGame -and (Test-Path (Join-Path $project '.itch-game'))) { $ItchGame = (Get-Content (Join-Path $project '.itch-game') -Raw).Trim() }
if (-not $ItchGame) { throw 'No itch.io target: set $env:ITCH_GAME or write <user>/<game> to .itch-game' }

function Invoke-Native([string] $what) {
  if ($LASTEXITCODE -ne 0) { throw "$what failed (exit $LASTEXITCODE)" }
}

$butler = (Get-Command butler -ErrorAction SilentlyContinue).Source
if (-not $butler) { $butler = Join-Path $env:LOCALAPPDATA 'butler\butler.exe' }
if (-not (Test-Path $butler)) { throw 'butler not found: install it from https://itch.io/docs/butler/ into %LOCALAPPDATA%\butler' }

if (-not $SkipTests) {
  & (Join-Path $project 'tests/run_tests.ps1') -Godot $Godot
  Invoke-Native 'Tests'
}

Write-Host 'Exporting the web build...'
if (Test-Path $build) { Remove-Item -Recurse -Force $build }
New-Item -ItemType Directory -Force $build | Out-Null
& $Godot --headless --path $project --import 2>&1 | Out-Null
& $Godot --headless --path $project --export-release 'Web' (Join-Path $build 'index.html') 2>&1 |
  Where-Object { $_ -match 'ERROR' } | ForEach-Object { Write-Warning $_ }
Invoke-Native 'Web export'
if (-not (Test-Path (Join-Path $build 'index.wasm'))) { throw 'Web export produced no index.wasm' }

$rev = git -C $project rev-parse --short HEAD
$dirty = if (git -C $project status --porcelain) { '-dirty' } else { '' }
$version = "$rev$dirty"

$pushArgs = @('push', $build, "${ItchGame}:html5", '--userversion', $version)
if ($NoPush) { $pushArgs += '--dry-run' }
& $butler @pushArgs 2>&1 | ForEach-Object { "$_" } | Where-Object { $_ -notmatch '^\s*▐' }
Invoke-Native 'butler push'
if (-not $NoPush) {
  $user, $game = $ItchGame -split '/'
  Write-Host "Pushed $version. Live once itch finishes processing: https://$user.itch.io/$game"
}

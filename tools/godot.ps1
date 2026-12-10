<#
.SYNOPSIS
  Find the Godot 4 executable. Dot-source it and call Resolve-Godot:
      . "$PSScriptRoot/godot.ps1"; $Godot = Resolve-Godot

  Looks, in order, at:
    1. $env:GODOT
    2. .godot-path in the project root (one line: the full path to the exe; git-ignored, per machine)
    3. godot / godot4 on PATH
  The setup skill (.claude/skills/setup-project) writes .godot-path on a new machine.
#>

function Resolve-Godot {
    if ($env:GODOT -and (Test-Path $env:GODOT)) { return $env:GODOT }
    $root = Split-Path -Parent $PSScriptRoot
    $file = Join-Path $root '.godot-path'
    if (Test-Path $file) {
        $p = (Get-Content $file -Raw).Trim().Trim('"')
        if ($p -and (Test-Path $p)) { return $p }
        throw ".godot-path points at '$p', which doesn't exist. Fix it or set `$env:GODOT."
    }
    foreach ($name in 'godot', 'godot4') {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
    }
    throw "Godot not found. Put the full path to the Godot 4 exe in .godot-path (project root) or set `$env:GODOT."
}

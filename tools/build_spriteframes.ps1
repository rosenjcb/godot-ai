<#
.SYNOPSIS
  Build a Godot 4 SpriteFrames resource (<Character>/sprite_frames.tres) from a character folder.

  Expected layout (the same layout the character-export zip uses, see docs/animation-pipeline.md):
    <Character>/
      metadata.json                         (optional, used for name/size)
      rotations/<direction>.png             -> animation "idle_<direction>"   (1 frame; an animation folder
                                               named Idle replaces the still in the directions it has)
      animations/<Anim>/<direction>/frame_000.png ...
                                            -> animation "<anim>_<direction>" (lowercase)
      animations/<Anim>/<direction>/frames.json   (optional per-frame timing: { "delays_ms": [...] }; nothing writes it today)

.EXAMPLE
  ./tools/build_spriteframes.ps1 -Character anims/Hero
  ./tools/build_spriteframes.ps1 -Character anims/Hero -Fps 12
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $Character,
    [double] $Fps = 10,           # default speed for animations with no frames.json
    [string] $Out                 # default: <Character>/sprite_frames.tres
)

$ErrorActionPreference = 'Stop'
$charDir = (Resolve-Path $Character).Path

# Find the Godot project root (folder containing project.godot) to build res:// paths.
$root = $charDir
while ($root -and -not (Test-Path (Join-Path $root 'project.godot'))) { $root = Split-Path $root -Parent }
if (-not $root) { throw "No project.godot found above $charDir" }
function To-Res([string] $p) { 'res://' + [IO.Path]::GetRelativePath($root, $p).Replace('\', '/') }

$exts = [System.Collections.Generic.List[string]]::new()
function Add-Tex([string] $p) { $exts.Add((To-Res $p)); return $exts.Count }   # 1-based id

$anims = [System.Collections.Generic.List[object]]::new()

# Idle stills from rotations/
$rotDir = Join-Path $charDir 'rotations'
if (Test-Path $rotDir) {
    foreach ($png in Get-ChildItem $rotDir -Filter *.png | Sort-Object Name) {
        $anims.Add([pscustomobject]@{
            name = "idle_$($png.BaseName.ToLower())"; speed = 5.0; loop = $true
            frames = @([pscustomobject]@{ id = (Add-Tex $png.FullName); duration = 1.0 })
        })
    }
}

# Frame sequences from animations/<Anim>/<direction>/
$animRoot = Join-Path $charDir 'animations'
if (Test-Path $animRoot) {
    foreach ($animDir in Get-ChildItem $animRoot -Directory | Sort-Object Name) {
        foreach ($dirDir in Get-ChildItem $animDir.FullName -Directory | Sort-Object Name) {
            $pngs = @(Get-ChildItem $dirDir.FullName -Filter 'frame_*.png' | Sort-Object Name)
            if (-not $pngs) { continue }

            $speed = $Fps
            $durations = @(1.0) * $pngs.Count
            $meta = Join-Path $dirDir.FullName 'frames.json'
            if (Test-Path $meta) {
                $d = @((Get-Content $meta -Raw | ConvertFrom-Json).delays_ms)
                if ($d.Count -eq $pngs.Count) {
                    # speed = 1 / average delay; per-frame duration = delay / average, so uneven timing survives.
                    $avg = ($d | Measure-Object -Average).Average
                    $speed = [math]::Round(1000 / $avg, 3)
                    $durations = $d | ForEach-Object { [math]::Round($_ / $avg, 4) }
                }
            }

            $frames = for ($i = 0; $i -lt $pngs.Count; $i++) {
                [pscustomobject]@{ id = (Add-Tex $pngs[$i].FullName); duration = $durations[$i] }
            }
            $anims.Add([pscustomobject]@{
                name = "$($animDir.Name.ToLower())_$($dirDir.Name.ToLower())"; speed = $speed; loop = $true
                frames = @($frames)
            })
        }
    }
}

# An animated idle (an animation folder renamed to Idle) replaces the still for its directions; the other
# directions keep their rotation still, so every direction still has an idle.
$seen = @{}
$kept = [System.Collections.Generic.List[object]]::new()
for ($i = $anims.Count - 1; $i -ge 0; $i--) {          # last wins: animations come after the stills
    if ($seen.ContainsKey($anims[$i].name)) { continue }
    $seen[$anims[$i].name] = $true
    $kept.Insert(0, $anims[$i])
}
$anims = $kept

if (-not $anims.Count) { throw "Nothing found under $charDir (need rotations/ and/or animations/)" }

# --- write .tres ---
$inv = [Globalization.CultureInfo]::InvariantCulture
$sb = [Text.StringBuilder]::new()
[void]$sb.AppendLine('[gd_resource type="SpriteFrames" format=3]').AppendLine()
for ($i = 0; $i -lt $exts.Count; $i++) {
    [void]$sb.AppendLine(('[ext_resource type="Texture2D" path="{0}" id="{1}"]' -f $exts[$i], ($i + 1)))
}
[void]$sb.AppendLine().AppendLine('[resource]')
$animStrs = foreach ($a in $anims) {
    $fs = ($a.frames | ForEach-Object {
        "{`n`"duration`": $($_.duration.ToString('0.0###', $inv)),`n`"texture`": ExtResource(`"$($_.id)`")`n}"
    }) -join ', '
    "{`n`"frames`": [$fs],`n`"loop`": $($a.loop.ToString().ToLower()),`n`"name`": &`"$($a.name)`",`n`"speed`": $($a.speed.ToString('0.0##', $inv))`n}"
}
[void]$sb.AppendLine("animations = [$($animStrs -join ', ')]")

if (-not $Out) { $Out = Join-Path $charDir 'sprite_frames.tres' }
[IO.File]::WriteAllText($Out, $sb.ToString(), [Text.UTF8Encoding]::new($false))

Write-Host "Wrote $(To-Res (Resolve-Path $Out).Path)"
$anims | ForEach-Object { Write-Host ("  {0,-24} {1,3} frames  {2} fps" -f $_.name, $_.frames.Count, $_.speed) }

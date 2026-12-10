<#
.SYNOPSIS
  Find where a character's feet sit in its frames and print the AnimatedSprite2D offset
  that puts the node origin at the feet (offset.y = canvas_center - feet_y).

.EXAMPLE
  ./tools/measure_anchor.ps1 -Character anims/Hero
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $Character,
    [int] $MaxFrames = 64            # how many PNGs to sample (idle + walk frames, else other animations, else rotations)
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$charDir = (Resolve-Path $Character).Path

# The frames the game plays decide the anchor: idle and walk. PixelLab template animations are often
# drawn a few px higher on the canvas than the rotations (8-13 px seen on v3-reference characters), so
# measuring the stills would leave the animated sprite floating above its shadow. Other animations
# come next (but not attacks and falls, which crouch or reach down), and the rotations only when a
# character has no animation yet.
$anims = Join-Path $charDir 'animations'
$all = @(Get-ChildItem $anims -Recurse -Filter 'frame_*.png' -ErrorAction SilentlyContinue)
$pngs = @($all | Where-Object { $_.FullName -match '[\\/]animations[\\/](Idle|Walk)[\\/]' })
if (-not $pngs) { $pngs = @($all | Where-Object { $_.FullName -notmatch '[\\/]animations[\\/](Attack\w*|Fall)[\\/]' }) }
if (-not $pngs) { $pngs = @(Get-ChildItem (Join-Path $charDir 'rotations') -Filter *.png -ErrorAction SilentlyContinue) }
$pngs = @($pngs | Select-Object -First $MaxFrames)
if (-not $pngs) { throw "No PNGs under $charDir" }

$feet = @(); $w = 0; $h = 0
foreach ($p in $pngs) {
    $bmp = [System.Drawing.Bitmap]::new($p.FullName)
    try {
        $w = $bmp.Width; $h = $bmp.Height
        $rect = [System.Drawing.Rectangle]::new(0, 0, $w, $h)
        $data = $bmp.LockBits($rect, 'ReadOnly', [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
        $bytes = [byte[]]::new($data.Stride * $h)
        [Runtime.InteropServices.Marshal]::Copy($data.Scan0, $bytes, 0, $bytes.Length)
        $bmp.UnlockBits($data)
        # Scan rows bottom-up for the first one with any non-transparent pixel (alpha = byte 3 of BGRA).
        for ($y = $h - 1; $y -ge 0; $y--) {
            $row = $y * $data.Stride; $hit = $false
            for ($x = 3; $x -lt $w * 4; $x += 4) { if ($bytes[$row + $x] -gt 0) { $hit = $true; break } }
            if ($hit) { $feet += $y; break }
        }
    } finally { $bmp.Dispose() }
}

$feetY = [int](($feet | Sort-Object)[[math]::Floor($feet.Count / 2)])   # median, robust to a raised foot
$offsetY = [int]($h / 2) - $feetY
Write-Host "canvas ${w}x${h}, feet at y=$feetY (median of $($feet.Count) frames)"
Write-Host "AnimatedSprite2D offset = Vector2(0, $offsetY)"
# Last line is machine-readable for other scripts.
[pscustomobject]@{ Width = $w; Height = $h; FeetY = $feetY; OffsetY = $offsetY }

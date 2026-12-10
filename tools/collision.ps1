<#
.SYNOPSIS
  Collision boxes measured from the art (docs/collision.spec.md). Dot-source it:  . "$PSScriptRoot/collision.ps1"

  Every collision shape of a prop or character comes from its rule in props/collision.json and the
  opaque pixels of its frame, never from numbers typed into a generator or a scene:
    sprite    : the box is the opaque rectangle of the frame (snug to the whole graphic)
    footprint : as wide as the opaque pixels, `depth` px deep, ending at the opaque bottom (the floor
                patch it stands on; you can walk behind its upper part)

  Get-PropBox     : the box of a catalog prop frame, in node coordinates (origin = base centre)
  Get-CharacterBox: the box of a character (median over its 8 idle rotations), in node coordinates
  Get-CapsuleFor  : a CapsuleShape2D (radius, height, rotation) that fills a box
#>

$script:CollisionProject = Split-Path -Parent $PSScriptRoot
$script:CollisionInv = [Globalization.CultureInfo]::InvariantCulture

Add-Type -AssemblyName System.Drawing
if (-not ('GodotAi.OpaqueScan' -as [type])) {
    Add-Type -TypeDefinition @'
namespace GodotAi {
    public static class OpaqueScan {
        // Opaque bounds (alpha > 0) of a region of BGRA bytes: x, y, w, h relative to the region; w = 0 if empty.
        public static int[] Rect(byte[] bytes, int stride, int rx, int ry, int rw, int rh) {
            int x0 = int.MaxValue, y0 = int.MaxValue, x1 = -1, y1 = -1;
            for (int y = ry; y < ry + rh; y++)
                for (int x = rx; x < rx + rw; x++)
                    if (bytes[y * stride + x * 4 + 3] > 0) {
                        if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
                    }
            if (x1 < 0) return new int[] { 0, 0, 0, 0 };
            return new int[] { x0 - rx, y0 - ry, x1 - x0 + 1, y1 - y0 + 1 };
        }
    }
}
'@
}

# Opaque rect (x, y, w, h relative to the region) of a region of a PNG; the whole image when $rw is 0.
function Get-OpaqueRect([string] $path, [int] $rx = 0, [int] $ry = 0, [int] $rw = 0, [int] $rh = 0) {
    $bmp = [System.Drawing.Bitmap]::new($path)
    try {
        if ($rw -le 0) { $rw = $bmp.Width; $rh = $bmp.Height }
        $data = $bmp.LockBits([System.Drawing.Rectangle]::new(0, 0, $bmp.Width, $bmp.Height), 'ReadOnly', [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
        $bytes = [byte[]]::new($data.Stride * $bmp.Height)
        [Runtime.InteropServices.Marshal]::Copy($data.Scan0, $bytes, 0, $bytes.Length)
        $bmp.UnlockBits($data)
        , [GodotAi.OpaqueScan]::Rect($bytes, $data.Stride, $rx, $ry, $rw, $rh)
    } finally { $bmp.Dispose() }
}

function Get-CollisionRules {
    $j = Get-Content (Join-Path $script:CollisionProject 'props/collision.json') -Raw | ConvertFrom-Json
    $r = @{}
    foreach ($p in $j.PSObject.Properties) { if (-not $p.Name.StartsWith('_')) { $r[$p.Name] = $p.Value } }
    $r
}

function Get-CollisionRule([string] $key) {
    if (-not $script:CollisionRules) { $script:CollisionRules = Get-CollisionRules }
    $rule = $script:CollisionRules[$key]
    if (-not $rule) { throw "no collision rule for '$key': add one to props/collision.json (docs/collision.spec.md)" }
    $rule
}

# Opaque rect (x, y, w, h in frame pixels) -> box by rule. $ox/$oy shift frame pixels to node coordinates.
function Resolve-Box($rule, [double] $x, [double] $y, [double] $w, [double] $h, [double] $ox, [double] $oy) {
    $left = $x + $ox; $bottom = $y + $h + $oy
    switch ($rule.mode) {
        'sprite'    { $top = $y + $oy }
        'footprint' { $d = [double]$rule.depth; if ($d -le 0) { throw "footprint rule needs depth > 0" }; $top = $bottom - [math]::Min($d, $h) }
        default     { throw "unknown collision mode '$($rule.mode)'" }
    }
    [pscustomobject]@{ X = $left + $w / 2; Y = ($top + $bottom) / 2; W = $w; H = $bottom - $top }
}

# Box of frame $frame of catalog prop $key, for a Sprite2D anchored at its base (offset = (0, -frame_height/2)).
function Get-PropBox($catalog, [string] $key, [int] $frame) {
    $rule = Get-CollisionRule $key
    $e = $catalog.$key
    if (-not $e) { throw "no catalog entry $key" }
    $fw = [int]$e.frame_width; $fh = [int]$e.frame_height
    $png = Join-Path $script:CollisionProject ($e.sheet -replace '^res://', '')
    $r = Get-OpaqueRect $png ($frame * $fw) 0 $fw $fh
    if ($r[2] -eq 0) { throw "$key#$frame has no opaque pixels" }
    Resolve-Box $rule $r[0] $r[1] $r[2] $r[3] (-$fw / 2) (-$fh)
}

# Box of a character from its anims/<Name>/rotations, for an AnimatedSprite2D with offset $offset (centred).
# Median edges over the 8 rotations: one shape fits every facing without the widest pose (a held board) ruling.
function Get-CharacterBox([string] $animsDir, [double] $offsetX, [double] $offsetY) {
    $rule = Get-CollisionRule $animsDir
    $pngs = Get-ChildItem (Join-Path $script:CollisionProject "$animsDir/rotations") -Filter *.png
    if (-not $pngs) { throw "no rotations under $animsDir" }
    $l = @(); $t = @(); $rt = @(); $b = @(); $fw = 0; $fh = 0
    foreach ($p in $pngs) {
        $img = [System.Drawing.Image]::FromFile($p.FullName); $fw = $img.Width; $fh = $img.Height; $img.Dispose()
        $r = Get-OpaqueRect $p.FullName
        $l += $r[0]; $t += $r[1]; $rt += $r[0] + $r[2]; $b += $r[1] + $r[3]
    }
    $med = { param($a) $s = @($a | Sort-Object); if ($s.Count % 2) { $s[($s.Count - 1) / 2] } else { ($s[$s.Count / 2 - 1] + $s[$s.Count / 2]) / 2 } }
    $x0 = & $med $l; $y0 = & $med $t; $x1 = & $med $rt; $y1 = & $med $b
    Resolve-Box $rule $x0 $y0 ($x1 - $x0) ($y1 - $y0) ($offsetX - $fw / 2) ($offsetY - $fh / 2)
}

# A capsule filling box $b: lying down (rotation 90 deg) when wider than tall.
function Get-CapsuleFor($b) {
    if ($b.W -ge $b.H) { [pscustomobject]@{ Radius = $b.H / 2; Height = $b.W; Rotation = [math]::PI / 2 } }
    else { [pscustomobject]@{ Radius = $b.W / 2; Height = $b.H; Rotation = 0.0 } }
}

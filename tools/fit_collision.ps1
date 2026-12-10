<#
.SYNOPSIS
  Fit every character's collision capsule to its art, check that nothing drifted, and draw a preview
  sheet of every collision box over its sprite (docs/collision.spec.md).

  Rules live in props/collision.json (one per asset: sprite or footprint). Props in levels get their
  boxes when the level generator runs (tools/gen_*.ps1 via tools/level_kit.ps1 and tools/collision.ps1);
  this script fits the hand-made character scenes (characters/**/*.tscn): the CollisionShape2D that is
  a direct child of the body gets a CapsuleShape2D filling the box measured from anims/<Name>/rotations.

.EXAMPLE
  ./tools/fit_collision.ps1            # fit every character scene and write props/_preview/collision_sheet.png
  ./tools/fit_collision.ps1 -Check     # change nothing; list scenes whose capsule doesn't match (exit 1)
  ./tools/fit_collision.ps1 -Scene characters/npcs/shopkeeper.tscn
#>
[CmdletBinding()]
param(
    [string] $Scene,                 # one scene; default: every characters/**/*.tscn
    [switch] $Check,                 # report only
    [switch] $NoPreview
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/collision.ps1"
$root = Split-Path -Parent $PSScriptRoot
$inv = [Globalization.CultureInfo]::InvariantCulture
function F([double] $v) { $v.ToString('0.0###', $inv) }

$scenes = if ($Scene) { @(Get-Item (Join-Path $root $Scene)) } else { Get-ChildItem (Join-Path $root 'characters') -Recurse -Filter *.tscn }
$bad = @(); $fitted = @()
foreach ($f in $scenes) {
    $rel = [IO.Path]::GetRelativePath($root, $f.FullName) -replace '\\', '/'
    $text = [IO.File]::ReadAllText($f.FullName)
    $nl = if ($text.Contains("`r`n")) { "`r`n" } else { "`n" }
    $blocks = [regex]::Split($text, '(?m)^(?=\[)')          # one block per [header]
    $sfId = ([regex]::Match($text, '\[ext_resource type="SpriteFrames" path="res://(anims/[^/"]+)/sprite_frames\.tres" id="([^"]+)"\]'))
    if (-not $sfId.Success) { continue }                      # not a character
    $anims = $sfId.Groups[1].Value
    $spriteI = -1; $shapeI = -1
    for ($i = 0; $i -lt $blocks.Count; $i++) {
        if ($blocks[$i] -match '^\[node name="[^"]+" type="AnimatedSprite2D" parent="\."') { $spriteI = $i }
        if ($blocks[$i] -match '^\[node name="[^"]+" type="CollisionShape2D" parent="\."') { $shapeI = $i }
    }
    if ($spriteI -lt 0 -or $shapeI -lt 0) { continue }
    if ($blocks[$spriteI] -match '(?m)^scale = ') { throw "$rel : the sprite is scaled; characters are drawn at scale 1" }
    $off = [regex]::Match($blocks[$spriteI], '(?m)^offset = Vector2\(([-\d.]+), ([-\d.]+)\)')
    $ox = if ($off.Success) { [double]::Parse($off.Groups[1].Value, $inv) } else { 0 }
    $oy = if ($off.Success) { [double]::Parse($off.Groups[2].Value, $inv) } else { 0 }

    $box = Get-CharacterBox $anims $ox $oy
    $cap = Get-CapsuleFor $box
    $shapeId = [regex]::Match($blocks[$shapeI], '(?m)^shape = SubResource\("([^"]+)"\)').Groups[1].Value
    $subI = -1
    for ($i = 0; $i -lt $blocks.Count; $i++) { if ($blocks[$i] -match "^\[sub_resource type=`"\w+`" id=`"$([regex]::Escape($shapeId))`"\]") { $subI = $i } }
    if ($subI -lt 0) { throw "$rel : shape $shapeId not found" }

    # the capsule and the node as they should be
    $sub = "[sub_resource type=`"CapsuleShape2D`" id=`"$shapeId`"]$nl" + "radius = $(F $cap.Radius)$nl" + "height = $(F $cap.Height)$nl$nl"
    $header, $rest = $blocks[$shapeI] -split '\r?\n', 2
    $kept = @($rest -split '\r?\n' | Where-Object { $_ -notmatch '^(position|rotation|shape) = ' })
    while ($kept.Count -and $kept[-1] -eq '') { $kept = @($kept | Select-Object -SkipLast 1) }
    $lines = @($header)
    if ($cap.Rotation -ne 0) { $lines += "rotation = 1.5707964" }
    $lines += "position = Vector2($(F $box.X), $(F $box.Y))"
    $lines += $kept
    $lines += "shape = SubResource(`"$shapeId`")"
    $node = ($lines -join $nl) + $nl + $nl

    $old = $blocks.Clone()
    $blocks[$subI] = $sub; $blocks[$shapeI] = $node
    $new = -join $blocks
    $summary = "$rel ($anims, $((Get-CollisionRule $anims).mode)): box $(F $box.W) x $(F $box.H) at ($(F $box.X), $(F $box.Y))"
    if ($new -ne $text) {
        if ($Check) { $bad += $summary }
        else { [IO.File]::WriteAllText($f.FullName, $new, [Text.UTF8Encoding]::new($false)); $fitted += "fitted  $summary" }
    } else { $fitted += "ok      $summary" }
}
$fitted | ForEach-Object { Write-Host $_ }
if ($Check -and $bad) { $bad | ForEach-Object { Write-Host "DRIFT   $_" -ForegroundColor Red }; Write-Host "run ./tools/fit_collision.ps1 to fit them"; exit 1 }

# --- preview: every rule's art with its opaque rect (grey) and its collision box (red) -------------
if ($Check -or $NoPreview) { return }
$catalog = Get-Content (Join-Path $root 'props/catalog.json') -Raw | ConvertFrom-Json
$Z = 2; $PAD = 8; $LABEL = 14
$cells = @()
foreach ($key in (Get-CollisionRules).Keys | Sort-Object) {
    if ($key.StartsWith('anims/')) {
        $png = Join-Path $root "$key/rotations/south.png"
        if (-not (Test-Path $png)) { continue }
        $img = [System.Drawing.Image]::FromFile($png)
        $fw = $img.Width; $fh = $img.Height
        # character box in frame pixels: node coords with offset 0 and the origin at the frame centre
        $b = Get-CharacterBox $key 0 0
        $cells += [pscustomobject]@{ Label = $key -replace '^anims/', ''; Img = $img; Src = [System.Drawing.Rectangle]::new(0, 0, $fw, $fh); Box = $b; Ox = $fw / 2; Oy = $fh / 2; Op = (Get-OpaqueRect $png) }
    } else {
        $e = $catalog.$key; if (-not $e) { continue }
        $png = Join-Path $root ($e.sheet -replace '^res://', '')
        $img = [System.Drawing.Image]::FromFile($png)
        $fw = [int]$e.frame_width; $fh = [int]$e.frame_height
        for ($fr = 0; $fr -lt $e.frames; $fr++) {
            $cells += [pscustomobject]@{ Label = "$key#$fr"; Img = $img; Src = [System.Drawing.Rectangle]::new($fr * $fw, 0, $fw, $fh); Box = (Get-PropBox $catalog $key $fr); Ox = $fw / 2; Oy = $fh; Op = (Get-OpaqueRect $png ($fr * $fw) 0 $fw $fh) }
        }
    }
}
$cellW = ($cells | ForEach-Object { $_.Src.Width } | Measure-Object -Maximum).Maximum * $Z + 2 * $PAD
$cellH = ($cells | ForEach-Object { $_.Src.Height } | Measure-Object -Maximum).Maximum * $Z + 2 * $PAD + $LABEL
$cols = [math]::Max(1, [math]::Floor(1800 / $cellW)); $rows = [math]::Ceiling($cells.Count / $cols)
$sheet = [System.Drawing.Bitmap]::new([int]($cols * $cellW), [int]($rows * $cellH))
$g = [System.Drawing.Graphics]::FromImage($sheet)
$g.InterpolationMode = 'NearestNeighbor'; $g.PixelOffsetMode = 'Half'
$g.Clear([System.Drawing.Color]::FromArgb(255, 58, 60, 66))
$font = [System.Drawing.Font]::new('Consolas', 9)
$red = [System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(255, 255, 60, 60), 2)
$grey = [System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(160, 255, 255, 255), 1)
$grey.DashStyle = 'Dash'
for ($i = 0; $i -lt $cells.Count; $i++) {
    $c = $cells[$i]
    $x0 = ($i % $cols) * $cellW + $PAD; $y0 = [math]::Floor($i / $cols) * $cellH + $PAD + $LABEL
    $g.DrawString($c.Label, $font, [System.Drawing.Brushes]::White, $x0, $y0 - $LABEL)
    $g.DrawImage($c.Img, [System.Drawing.Rectangle]::new($x0, $y0, $c.Src.Width * $Z, $c.Src.Height * $Z), $c.Src, 'Pixel')
    $g.DrawRectangle($grey, $x0 + $c.Op[0] * $Z, $y0 + $c.Op[1] * $Z, $c.Op[2] * $Z, $c.Op[3] * $Z)
    $bx = ($c.Box.X - $c.Box.W / 2 + $c.Ox) * $Z; $by = ($c.Box.Y - $c.Box.H / 2 + $c.Oy) * $Z
    $g.DrawRectangle($red, [float]($x0 + $bx), [float]($y0 + $by), [float]($c.Box.W * $Z), [float]($c.Box.H * $Z))
}
$g.Dispose()
$out = Join-Path $root 'props/_preview/collision_sheet.png'
$sheet.Save($out, [System.Drawing.Imaging.ImageFormat]::Png); $sheet.Dispose()
$cells | ForEach-Object { $_.Img } | Select-Object -Unique | ForEach-Object { $_.Dispose() }
Write-Host "preview: $out (red = collision box, dashed = opaque pixels)"

<#
.SYNOPSIS
  INTERNAL STEP: tools/fetch_pixellab.ps1 calls this. Don't run it on hand-made folders; add the
  asset to props/pixellab.json with fetch_pixellab.ps1 instead.

  Packs a staged folder (PL_<category>__<name>/rotations/PL_<category>__<name>[_N].png + metadata.json)
  into one horizontal sprite sheet per group, props/<category>/<name>.png, and keeps
  props/catalog.json + the contact sheet up to date. Incremental: existing frames keep their index,
  identical images (pixel hash) are skipped, new variants are appended.

  In Godot: Sprite2D.texture = the sheet, hframes = catalog frames, frame = variant index.

.EXAMPLE
  ./tools/pack_props.ps1 -ContactSheetOnly      # just re-render props/_preview/contact_sheet.png
#>
[CmdletBinding()]
param(
    [string] $Source,                  # staged folder (from fetch_pixellab.ps1)
    [string] $Dest = 'props',
    [switch] $ContactSheetOnly
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

$dest = (New-Item -ItemType Directory -Force $Dest).FullName
$root = $dest
while ($root -and -not (Test-Path (Join-Path $root 'project.godot'))) { $root = Split-Path $root -Parent }
if (-not $root) { throw "No project.godot above $dest" }
function To-Res([string] $p) { 'res://' + [IO.Path]::GetRelativePath($root, $p).Replace('\', '/') }

$catalogPath = Join-Path $dest 'catalog.json'

$catalog = [ordered]@{}
if (Test-Path $catalogPath) {
    foreach ($e in (Get-Content $catalogPath -Raw | ConvertFrom-Json).PSObject.Properties) { $catalog[$e.Name] = $e.Value }
}


function Get-PixelHash([System.Drawing.Bitmap] $bmp) {
    $rect = [System.Drawing.Rectangle]::new(0, 0, $bmp.Width, $bmp.Height)
    $data = $bmp.LockBits($rect, 'ReadOnly', [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $bytes = [byte[]]::new($data.Stride * $bmp.Height)
    [Runtime.InteropServices.Marshal]::Copy($data.Scan0, $bytes, 0, $bytes.Length)
    $bmp.UnlockBits($data)
    "$($bmp.Width)x$($bmp.Height):" + [Convert]::ToHexString([Security.Cryptography.SHA1]::HashData($bytes)).Substring(0, 16)
}

function New-Canvas([int] $w, [int] $h) {
    $b = [System.Drawing.Bitmap]::new($w, $h, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($b)
    $g.InterpolationMode = 'NearestNeighbor'; $g.PixelOffsetMode = 'Half'; $g.Clear([System.Drawing.Color]::Transparent)
    return $b, $g
}

function Write-ContactSheet {
    $preview = Join-Path $dest '_preview'
    New-Item -ItemType Directory -Force $preview | Out-Null
    Set-Content (Join-Path $preview '.gdignore') ''          # keep Godot from importing previews
    $cell = 80; $labelW = 200; $pad = 16
    $keys = @($catalog.Keys | Sort-Object)
    $maxFrames = ($keys | ForEach-Object { $catalog[$_].frames } | Measure-Object -Maximum).Maximum
    $W = $labelW + $maxFrames * $cell; $H = $keys.Count * ($cell + $pad) + 8
    $sheet, $g = New-Canvas $W $H
    $g.Clear([System.Drawing.Color]::FromArgb(222, 204, 160))
    $font = [System.Drawing.Font]::new('Arial', 9, [System.Drawing.FontStyle]::Bold)
    $small = [System.Drawing.Font]::new('Arial', 7)
    $y = 4
    foreach ($k in $keys) {
        $e = $catalog[$k]
        $g.DrawString("$k`n[$($e.frames)] $($e.frame_width)x$($e.frame_height)", $font, [System.Drawing.Brushes]::Black, 4, [single]($y + 24))
        $img = [System.Drawing.Bitmap]::new([IO.MemoryStream]::new([IO.File]::ReadAllBytes((Join-Path $root ($e.sheet -replace '^res://', '')))))
        $s = [math]::Min(($cell - 6) / $e.frame_width, ($cell - 6) / $e.frame_height)
        for ($i = 0; $i -lt $e.frames; $i++) {
            $x = $labelW + $i * $cell
            $src = [System.Drawing.Rectangle]::new($i * $e.frame_width, 0, $e.frame_width, $e.frame_height)
            $dst = [System.Drawing.RectangleF]::new($x + 3, $y + 3, $e.frame_width * $s, $e.frame_height * $s)
            $g.DrawImage($img, $dst, $src, [System.Drawing.GraphicsUnit]::Pixel)
            $g.DrawString("$i", $small, [System.Drawing.Brushes]::Black, [single]($x + 2), [single]($y + $cell))
        }
        $img.Dispose()
        $y += $cell + $pad
    }
    $out = Join-Path $preview 'contact_sheet.png'
    $sheet.Save($out); $g.Dispose(); $sheet.Dispose()
    Write-Host "Contact sheet: $out"
}

if ($ContactSheetOnly) { Write-ContactSheet; return }
if (-not $Source) { throw "-Source is required (a folder staged by tools/fetch_pixellab.ps1)" }

# --- gather source images -------------------------------------------------
$src = (Resolve-Path $Source).Path
try {
    # prompt/view per png file name, from any metadata.json in the export
    $meta = @{}
    foreach ($mf in Get-ChildItem $src -Recurse -Filter metadata.json) {
        foreach ($o in @((Get-Content $mf.FullName -Raw | ConvertFrom-Json).objects)) {
            foreach ($r in $o.rotations.PSObject.Properties) { $meta[[IO.Path]::GetFileNameWithoutExtension($r.Value)] = $o }
        }
    }

    $pngs = Get-ChildItem $src -Recurse -Filter *.png | Where-Object { $_.Directory.Name -eq 'rotations' }
    $groups = $pngs | Group-Object { $_.BaseName -replace '_\d+$', '' }
    foreach ($grp in $groups | Sort-Object Name) {
        $raw = $grp.Name
        if ($raw -notmatch '^PL_([a-z0-9_]+?)__([a-z0-9_]+)$') { throw "Unexpected group '$raw': stage with tools/fetch_pixellab.ps1 (PL_<category>__<name>)" }
        $key = "$($Matches[1])/$($Matches[2])"                # category/name
        $files = $grp.Group | Sort-Object { if ($_.BaseName -match '_(\d+)$') { [int]$Matches[1] } else { 1 } }

        # existing frames first (stable indices), then new unique ones
        $frames = [System.Collections.Generic.List[System.Drawing.Bitmap]]::new()
        $hashes = [System.Collections.Generic.List[string]]::new()
        $sources = [System.Collections.Generic.List[string]]::new()
        $entry = $catalog[$key]
        if ($entry) {
            # load from memory: a Bitmap opened on the file (and its Clone()s) keeps it locked, so the Save below would fail
            $sheetImg = [System.Drawing.Bitmap]::new([IO.MemoryStream]::new([IO.File]::ReadAllBytes((Join-Path $root ($entry.sheet -replace '^res://', '')))))
            for ($i = 0; $i -lt $entry.frames; $i++) {
                $f = $sheetImg.Clone([System.Drawing.Rectangle]::new($i * $entry.frame_width, 0, $entry.frame_width, $entry.frame_height), [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
                $frames.Add($f); $hashes.Add($entry.hashes[$i]); $sources.Add($entry.sources[$i])
            }
            $sheetImg.Dispose()
        }
        $added = 0
        foreach ($f in $files) {
            $tmpBmp = [System.Drawing.Bitmap]::new($f.FullName)
            $bmp = $tmpBmp.Clone([System.Drawing.Rectangle]::new(0, 0, $tmpBmp.Width, $tmpBmp.Height), [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
            $tmpBmp.Dispose()
            $h = Get-PixelHash $bmp
            if ($hashes.Contains($h)) { $bmp.Dispose(); continue }
            $frames.Add($bmp); $hashes.Add($h); $sources.Add($f.BaseName); $added++
        }
        if ($added -eq 0 -and $entry) { $frames | ForEach-Object Dispose; Write-Host ("  {0,-34} {1,3} frames (no change)" -f $key, $frames.Count); continue }

        # frame size = max over variants; smaller ones are bottom-centered
        $fw = ($frames | Measure-Object Width -Maximum).Maximum
        $fh = ($frames | Measure-Object Height -Maximum).Maximum
        $sheet, $g = New-Canvas ($fw * $frames.Count) $fh
        for ($i = 0; $i -lt $frames.Count; $i++) {
            $b = $frames[$i]
            $g.DrawImage($b, [System.Drawing.Rectangle]::new($i * $fw + [int](($fw - $b.Width) / 2), $fh - $b.Height, $b.Width, $b.Height))
        }
        $g.Dispose()
        $out = Join-Path $dest "$key.png"
        New-Item -ItemType Directory -Force (Split-Path $out) | Out-Null
        $sheet.Save($out, [System.Drawing.Imaging.ImageFormat]::Png); $sheet.Dispose()

        $m = $meta[$files[0].BaseName]
        $catalog[$key] = [ordered]@{
            sheet = To-Res $out
            frames = $frames.Count
            frame_width = $fw
            frame_height = $fh
            prompt = if ($m) { $m.prompt } elseif ($entry) { $entry.prompt } else { $raw -replace '_', ' ' }
            view = if ($m) { $m.view } elseif ($entry) { $entry.view } else { $null }
            raw_name = $raw
            sources = @($sources)
            hashes = @($hashes)
        }
        $frames | ForEach-Object Dispose
        Write-Host ("  {0,-34} {1,3} frames (+{2})  {3}x{4}" -f $key, $catalog[$key].frames, $added, $fw, $fh)
    }

    $sorted = [ordered]@{}; foreach ($k in $catalog.Keys | Sort-Object) { $sorted[$k] = $catalog[$k] }
    $catalog = $sorted
    $catalog | ConvertTo-Json -Depth 5 | Set-Content -Encoding utf8 $catalogPath
    Write-ContactSheet
} finally { }

<#
.SYNOPSIS
  THE way props get into the game. Every prop sheet in props/ is built from props/pixellab.json.

  props/pixellab.json (committed) records every PixelLab asset the game uses:
      { "category/name": [ { "id": "<uuid>", "kind": "map_object", "prompt": "...", "view": "low top-down" }, ... ] }
  The list order is the frame order of props/<category>/<name>.png.

  This script downloads each entry once (cache: .cache/pixellab/<id>.png, git-ignored),
  trims the transparent border unless the entry has "trim": false (so the bottom of every frame is
  where the object meets the ground), stages the images as PL_<category>__<name>/rotations/..., and
  calls pack_props.ps1 on that. Packing is incremental, so existing frame indices never change.

  kind:  map_object  -> https://api.pixellab.ai/mcp/map-objects/<id>/download   (create_map_object)
         object      -> https://api.pixellab.ai/mcp/objects/<id>/download       (1-direction object, e.g. made on the website)
         url         -> the entry's "url" field (tiles from get_tiles_pro, get_image results, ...)
         file        -> the entry's "url" is a committed PNG under props/_source/ (an image edited by hand or by a script)

.EXAMPLE
  # record + pull one new asset (appends to the group; creates it if new)
  ./tools/fetch_pixellab.ps1 -Key props/crate -Id 1d9219d4-... -Prompt "wooden crate of apples"
  # re-pull everything listed in props/pixellab.json (only downloads what isn't cached)
  ./tools/fetch_pixellab.ps1
  ./tools/fetch_pixellab.ps1 -NoTrim -Key ... -Id ...      # keep the full canvas (tiles)
  ./tools/fetch_pixellab.ps1 -Remove props/bad_group     # drop a bad group everywhere
  # replace frames in place (a detail pass, a redraw): point the entries at the new PNGs in
  # props/pixellab.json, then rebuild the group from the manifest in order (same frame indices)
  ./tools/fetch_pixellab.ps1 -Rebuild buildings/storefront
  # a pilot (free hand drawing, see docs/pilot.spec.md), then its promotion once the user approves it
  ./tools/fetch_pixellab.ps1 -Key fixtures/stall -Id file-fixtures-stall -Kind file -Url props/_source/fixtures/stall.png -NoTrim `
      -Stage pilot -Style blocky -Recipe props/_source/fixtures/stall.recipe.json -Prompt "hand-drawn: market stall"
  ./tools/fetch_pixellab.ps1 -Promote fixtures/stall           # stage pilot -> final (no re-pack)
#>
[CmdletBinding()]
param(
    [string] $Key,                    # category/name to add to (with -Id)
    [string] $Id,
    [ValidateSet('map_object', 'object', 'url', 'file')] [string] $Kind = 'map_object',
    [string] $Url,
    [string] $Prompt = '',
    [string] $View = 'low top-down',
    [switch] $NoTrim,
    [string] $Remove,                 # category/name to delete from manifest, catalog and props/
    [ValidateSet('', 'pilot', 'final')] [string] $Stage = '',   # pilot = free hand drawing awaiting review (docs/pilot.spec.md)
    [string] $Recipe,                 # the drawing's recipe under props/_source/ (required for -Stage pilot)
    [string] $Style = '',          # the house style id from art/palette.json "style" (docs/art-style.spec.md; required for every entry)
    [string] $Promote,                # category/name: mark every entry of the group final
    [string] $Rebuild,                # category/name: re-pack the group from the manifest in order (replaces changed frames in place)
    [string] $Manifest = 'props/pixellab.json',
    [string] $Cache = '.cache/pixellab'
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Split-Path -Parent $here
Push-Location $root
$prevCwd = [Environment]::CurrentDirectory
[Environment]::CurrentDirectory = $root      # .NET file calls (ReadAllBytes, ...) resolve relative paths against this
try {
    $man = [ordered]@{}
    if (Test-Path $Manifest) {
        foreach ($p in (Get-Content $Manifest -Raw | ConvertFrom-Json).PSObject.Properties) { $man[$p.Name] = @($p.Value) }
    }

    if ($Remove) {
        # drop a whole group: manifest, catalog, sheet (grep levels/ and tools/gen_*.ps1 for references first!)
        $cat = [ordered]@{}; foreach ($p in (Get-Content 'props/catalog.json' -Raw | ConvertFrom-Json).PSObject.Properties) { $cat[$p.Name] = $p.Value }
        if ($cat.Contains($Remove)) { Remove-Item -ErrorAction SilentlyContinue ($cat[$Remove].sheet -replace '^res://', ''), (($cat[$Remove].sheet -replace '^res://', '') + '.import'); $cat.Remove($Remove) }
        $cat | ConvertTo-Json -Depth 5 | Set-Content -Encoding utf8 'props/catalog.json'
        $man.Remove($Remove)
        $man | ConvertTo-Json -Depth 5 | Set-Content -Encoding utf8 $Manifest
        & (Join-Path $here 'pack_props.ps1') -ContactSheetOnly
        Write-Host "Removed $Remove"
        return
    }

    if ($Rebuild) {
        # forget the packed sheet so the group is packed fresh, frame i = manifest entry i; the fetch below does the rest
        if (-not $man.Contains($Rebuild)) { throw "no group $Rebuild in $Manifest" }
        $cat = [ordered]@{}; foreach ($p in (Get-Content 'props/catalog.json' -Raw | ConvertFrom-Json).PSObject.Properties) { $cat[$p.Name] = $p.Value }
        if ($cat.Contains($Rebuild)) { Remove-Item -ErrorAction SilentlyContinue ($cat[$Rebuild].sheet -replace '^res://', ''); $cat.Remove($Rebuild) }
        $cat | ConvertTo-Json -Depth 5 | Set-Content -Encoding utf8 'props/catalog.json'
        Write-Host "Rebuilding $Rebuild from $Manifest"
    }

    if ($Promote) {
        if (-not $man.Contains($Promote)) { throw "no group $Promote in $Manifest" }
        foreach ($e in $man[$Promote]) { $e | Add-Member -Force -NotePropertyName stage -NotePropertyValue 'final' }
        $man | ConvertTo-Json -Depth 5 | Set-Content -Encoding utf8 $Manifest
        Write-Host "Promoted $Promote to final ($(@($man[$Promote]).Count) entries)"
        return
    }

    if ($Id) {
        if ($Stage -eq 'pilot') {
            if ($Kind -notin 'url', 'file') { throw "-Stage pilot is for free hand drawings: use -Kind file or url" }
            if (-not $Recipe -or -not (Test-Path $Recipe)) { throw "-Stage pilot needs -Recipe <existing recipe json under props/_source/>" }
        }
        if (-not $Key -or $Key -notmatch '^[a-z0-9_]+/[a-z0-9_]+$') { throw "-Key must be category/name in snake_case (got '$Key')" }
        if ($Kind -in 'url', 'file' -and -not $Url) { throw "-Kind $Kind needs -Url" }
        $list = [System.Collections.ArrayList]::new()     # (an empty list returned from an `if` would unroll to $null)
        if ($man.Contains($Key)) { $list.AddRange(@($man[$Key])) }
        if (-not ($list | Where-Object { $_.id -eq $Id })) {
            $e = [ordered]@{ id = $Id; kind = $Kind; prompt = $Prompt; view = $View }
            if ($Url) { $e.url = $Url }
            if ($NoTrim) { $e.trim = $false }
            if ($Stage) { $e.stage = $Stage }
            if ($Style) { $e.style = $Style }
            if ($Recipe) { $e.recipe = ($Recipe -replace '\\', '/') }
            [void]$list.Add([pscustomobject]$e)
        }
        $man[$Key] = @($list)
        $sorted = [ordered]@{}; foreach ($k in $man.Keys | Sort-Object) { $sorted[$k] = $man[$k] }
        $sorted | ConvertTo-Json -Depth 5 | Set-Content -Encoding utf8 $Manifest
        $man = $sorted
    }
    if ($man.Count -eq 0) { Write-Host "Nothing in $Manifest"; return }

    New-Item -ItemType Directory -Force $Cache | Out-Null

    $stagingDir = Join-Path ([IO.Path]::GetTempPath()) ("pixellab_" + [guid]::NewGuid().ToString('N'))
    $metaObjs = [System.Collections.ArrayList]::new()


    foreach ($k in $man.Keys) {
        $raw = 'PL_' + ($k -replace '/', '__')       # pack_props.ps1 turns this back into category/name
        $dir = Join-Path $stagingDir "$raw/rotations"
        New-Item -ItemType Directory -Force $dir | Out-Null
        $i = 0
        foreach ($e in $man[$k]) {
            $cached = Join-Path $Cache "$($e.id).png"
            if ($e.kind -eq 'file') { $cached = $e.url; if (-not (Test-Path $cached)) { throw "$k [$i]: missing local file $cached" } }
            if (-not (Test-Path $cached)) {
                $u = switch ($e.kind) {
                    'map_object' { "https://api.pixellab.ai/mcp/map-objects/$($e.id)/download" }
                    'object'     { "https://api.pixellab.ai/mcp/objects/$($e.id)/download" }
                    'url'        { $e.url }
                }
                Write-Host "  download $k [$i] $($e.id)"
                Invoke-WebRequest -Uri $u -OutFile $cached -MaximumRetryCount 3 -RetryIntervalSec 5
                $sig = [IO.File]::ReadAllBytes($cached)[0..3]
                if ($sig[0] -ne 0x89 -or $sig[1] -ne 0x50) { Remove-Item $cached; throw "$k [$i]: download is not a PNG (still generating, or a ZIP?): $u" }
            }
            $name = if ($i -eq 0) { $raw } else { "${raw}_$($i + 1)" }
            $out = Join-Path $dir "$name.png"
            $src = [System.Drawing.Bitmap]::new([IO.MemoryStream]::new([IO.File]::ReadAllBytes($cached)))
            $bmp = $src.Clone([System.Drawing.Rectangle]::new(0, 0, $src.Width, $src.Height), [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
            $src.Dispose()
            $trim = -not ($e.PSObject.Properties['trim'] -and $e.trim -eq $false)
            if ($trim) {
                # opaque bounds (alpha > 0)
                $r = [System.Drawing.Rectangle]::new(0, 0, $bmp.Width, $bmp.Height)
                $d = $bmp.LockBits($r, 'ReadOnly', [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
                $bytes = [byte[]]::new($d.Stride * $bmp.Height)
                [Runtime.InteropServices.Marshal]::Copy($d.Scan0, $bytes, 0, $bytes.Length)
                $bmp.UnlockBits($d)
                $x0 = $bmp.Width; $y0 = $bmp.Height; $x1 = -1; $y1 = -1
                for ($y = 0; $y -lt $bmp.Height; $y++) {
                    $row = $y * $d.Stride
                    for ($x = 0; $x -lt $bmp.Width; $x++) {
                        if ($bytes[$row + $x * 4 + 3] -gt 0) {
                            if ($x -lt $x0) { $x0 = $x }; if ($x -gt $x1) { $x1 = $x }
                            if ($y -lt $y0) { $y0 = $y }; if ($y -gt $y1) { $y1 = $y }
                        }
                    }
                }
                if ($x1 -ge 0) {
                    $c = $bmp.Clone([System.Drawing.Rectangle]::new($x0, $y0, $x1 - $x0 + 1, $y1 - $y0 + 1), $bmp.PixelFormat)
                    $bmp.Dispose(); $bmp = $c
                }
            }
            $bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
            [void]$metaObjs.Add([ordered]@{ prompt = $e.prompt; view = $e.view; pixellab_id = $e.id; rotations = [ordered]@{ south = "$name.png" } })
            $i++
        }
    }
    [ordered]@{ objects = @($metaObjs) } | ConvertTo-Json -Depth 5 | Set-Content -Encoding utf8 (Join-Path $stagingDir 'metadata.json')

    & (Join-Path $here 'pack_props.ps1') -Source $stagingDir
    Remove-Item $stagingDir -Recurse -Force
} finally { [Environment]::CurrentDirectory = $prevCwd; Pop-Location }

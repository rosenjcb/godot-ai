<#
.SYNOPSIS
  Shared helpers (dot-source this): read the `resource_ids` of *.spec.md files and work out which
  PixelLab assets a spec's sources use. Used by check_spec_assets.ps1 (pre-commit) and fetch_spec_assets.ps1.

  resource_ids entries (frontmatter, flow list):
      character:<uuid>     a PixelLab character   (anims/pixellab.json; tools/fetch_character.ps1)
      map_object:<uuid>    a PixelLab map object  (props/pixellab.json; tools/fetch_pixellab.ps1)
      object:<uuid>        a PixelLab object      (props/pixellab.json)
      props:<cat/name>     a whole prop sheet from props/pixellab.json. Use it for sheets made of many
                           objects (a food or decor set) or of non-PixelLab frames (url/file).
#>

function Read-SpecFrontmatter([string] $Path) {
    $lines = Get-Content -LiteralPath $Path
    $fm = [ordered]@{}
    if (-not $lines -or $lines[0].Trim() -ne '---') { return $fm }
    for ($i = 1; $i -lt $lines.Count -and $lines[$i].Trim() -ne '---'; $i++) {
        if ($lines[$i] -match '^([A-Za-z_][\w-]*):\s*(.*)$') {
            $k = $Matches[1]; $v = $Matches[2].Trim()
            if ($v -match '^\[(.*)\]$') {
                $fm[$k] = @($Matches[1] -split ',' | ForEach-Object { $_.Trim().Trim('"', "'") } | Where-Object { $_ })
            } else { $fm[$k] = $v.Trim('"', "'") }
        }
    }
    return $fm
}

function Get-AssetManifests([string] $Root) {
    $chars = [ordered]@{}; $props = [ordered]@{}
    $a = Join-Path $Root 'anims/pixellab.json'; $p = Join-Path $Root 'props/pixellab.json'
    if (Test-Path $a) { foreach ($x in (Get-Content $a -Raw | ConvertFrom-Json).PSObject.Properties) { $chars[$x.Name] = $x.Value } }
    if (Test-Path $p) { foreach ($x in (Get-Content $p -Raw | ConvertFrom-Json).PSObject.Properties) { $props[$x.Name] = @($x.Value) } }
    [pscustomobject]@{ Characters = $chars; Props = $props }
}

## Assets a source file uses directly: res://anims/<folder>/... and res://props/<cat>/<name>.png.
## PackedScene instances aren't followed: each scene's own spec covers its own art.
function Get-SourceAssets([string] $File, $Manifests) {
    $out = [System.Collections.Generic.List[string]]::new()
    if (-not (Test-Path -LiteralPath $File) -or $File -notmatch '\.(tscn|tres|gd)$') { return $out }
    $text = Get-Content -LiteralPath $File -Raw
    foreach ($m in [regex]::Matches($text, 'res://anims/([^/"]+)/')) {
        if ($Manifests.Characters.Contains($m.Groups[1].Value)) { $out.Add("anims:" + $m.Groups[1].Value) }
    }
    foreach ($m in [regex]::Matches($text, 'res://props/([a-z0-9_]+/[a-z0-9_]+)\.png')) {
        if ($Manifests.Props.Contains($m.Groups[1].Value)) { $out.Add("props:" + $m.Groups[1].Value) }
    }
    return @($out | Select-Object -Unique)
}

## Is an asset ("anims:<folder>" / "props:<key>") covered by a spec's resource_ids?
function Test-AssetCovered([string] $Asset, [string[]] $Ids, $Manifests) {
    $kind, $name = $Asset -split ':', 2
    if ($kind -eq 'anims') { return $Ids -contains "character:$($Manifests.Characters[$name].id)" }
    if ($Ids -contains "props:$name") { return $true }
    $sheetIds = @($Manifests.Props[$name] | Where-Object { $_.kind -in 'map_object', 'object' } | ForEach-Object { "$($_.kind):$($_.id)" })
    return $sheetIds.Count -gt 0 -and $sheetIds.Count -eq @($Manifests.Props[$name]).Count -and
        -not ($sheetIds | Where-Object { $Ids -notcontains $_ })
}

## Does a resource_ids entry exist in the manifests? Returns $null if fine, else the problem.
function Test-ResourceId([string] $Entry, $Manifests) {
    if ($Entry -notmatch '^(character|map_object|object|props):(.+)$') { return "'$Entry' is not character:<uuid>, map_object:<uuid>, object:<uuid> or props:<category/name>" }
    $kind = $Matches[1]; $val = $Matches[2]
    switch ($kind) {
        'character' { if (-not ($Manifests.Characters.Values | Where-Object id -eq $val)) { return "character $val is not in anims/pixellab.json (add it: tools/fetch_character.ps1 -Id $val -Folder <Name>)" } }
        'props'     { if (-not $Manifests.Props.Contains($val)) { return "prop sheet $val is not in props/pixellab.json" } }
        default     { if (-not ($Manifests.Props.Values | ForEach-Object { $_ } | Where-Object { $_.id -eq $val -and $_.kind -eq $kind })) { return "$kind $val is not in props/pixellab.json" } }
    }
    return $null
}

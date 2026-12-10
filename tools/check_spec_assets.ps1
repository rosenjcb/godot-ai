<#
.SYNOPSIS
  Every spec that describes something with art must say which PixelLab assets it is, in its
  frontmatter `resource_ids` (format: tools/spec_assets.ps1). Run by the pre-commit hook (.githooks/).

  Fails when:
    - a spec's sources (.tscn/.tres/.gd) use a character (res://anims/<folder>/) or a prop sheet
      (res://props/<cat>/<name>.png) that its resource_ids don't list;
    - a resource_ids entry is malformed or isn't in anims/pixellab.json / props/pixellab.json;
    - a character in anims/pixellab.json isn't listed by any spec (a new character needs a spec).

.EXAMPLE
  ./tools/check_spec_assets.ps1
#>
[CmdletBinding()]
param([string] $Root)

$ErrorActionPreference = 'Stop'
if (-not $Root) { $Root = Split-Path -Parent $PSScriptRoot }
. (Join-Path $PSScriptRoot 'spec_assets.ps1')

$man = Get-AssetManifests $Root
$errors = [System.Collections.Generic.List[string]]::new()
$listed = [System.Collections.Generic.HashSet[string]]::new()

$specs = Get-ChildItem $Root -Recurse -File -Filter *.spec.md | Where-Object { $_.FullName -notmatch '[\\/](\.godot|\.git|\.cache|node_modules)[\\/]' }
foreach ($spec in $specs) {
    $rel = [IO.Path]::GetRelativePath($Root, $spec.FullName) -replace '\\', '/'
    $fm = Read-SpecFrontmatter $spec.FullName
    $ids = @($fm['resource_ids'] | Where-Object { $_ })
    foreach ($id in $ids) {
        $problem = Test-ResourceId $id $man
        if ($problem) { $errors.Add("${rel}: resource_ids: $problem") } else { [void]$listed.Add($id) }
    }
    foreach ($src in @($fm['sources'])) {
        $path = Join-Path $spec.DirectoryName $src
        foreach ($asset in Get-SourceAssets $path $man) {
            if (-not (Test-AssetCovered $asset $ids $man)) {
                $kind, $name = $asset -split ':', 2
                $want = if ($kind -eq 'anims') { "character:$($man.Characters[$name].id)" } else {
                    $e = @($man.Props[$name]); if ($e.Count -eq 1 -and $e[0].kind -in 'map_object', 'object') { "$($e[0].kind):$($e[0].id)" } else { "props:$name" } }
                $errors.Add("${rel}: $src uses $asset; add $want to resource_ids")
            }
        }
    }
}

foreach ($f in $man.Characters.Keys) {
    $c = $man.Characters[$f]
    if (-not $listed.Contains("character:$($c.id)")) {
        $errors.Add("anims/pixellab.json: character $f ($($c.id), used by $($c.used_by)) is in no spec's resource_ids; give its scene a spec listing character:$($c.id)")
    }
}

if ($errors.Count) {
    Write-Host "Spec asset check failed ($($errors.Count)):" -ForegroundColor Red
    $errors | ForEach-Object { Write-Host "  $_" }
    Write-Host "resource_ids format: tools/spec_assets.ps1. Fetch a spec's assets: tools/fetch_spec_assets.ps1 -Spec <file>"
    exit 1
}
Write-Host "Spec asset check OK ($($specs.Count) specs)"

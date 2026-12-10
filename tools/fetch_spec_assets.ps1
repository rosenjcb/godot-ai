<#
.SYNOPSIS
  Pull the PixelLab assets a spec lists in its frontmatter `resource_ids` (format: tools/spec_assets.ps1).
  Characters go through fetch_character.ps1 (by the folder the manifest records for that id; -Folder
  names a character that isn't recorded yet). Prop ids and sheets re-run fetch_pixellab.ps1, which
  rebuilds every sheet incrementally from cache, so only missing images download.

.EXAMPLE
  ./tools/fetch_spec_assets.ps1 -Spec characters/enemies/enemy.spec.md
  ./tools/fetch_spec_assets.ps1 -Spec characters/npcs/npc.spec.md -WhatIf     # just list what it would fetch
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)] [string] $Spec,
    [string] $Folder                    # folder name for a character id that isn't in anims/pixellab.json yet
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot 'spec_assets.ps1')
$man = Get-AssetManifests $root
$ids = @((Read-SpecFrontmatter (Resolve-Path $Spec).Path)['resource_ids'] | Where-Object { $_ })
if (-not $ids) { throw "$Spec has no resource_ids" }

$props = $false
foreach ($id in $ids) {
    $kind, $val = $id -split ':', 2
    if ($kind -eq 'character') {
        $f = $man.Characters.Keys | Where-Object { $man.Characters[$_].id -eq $val } | Select-Object -First 1
        if ($PSCmdlet.ShouldProcess("character $val -> anims/$(if ($f) { $f } else { $Folder })", 'fetch')) {
            if ($f) { & (Join-Path $PSScriptRoot 'fetch_character.ps1') -Folder $f }
            elseif ($Folder) { & (Join-Path $PSScriptRoot 'fetch_character.ps1') -Id $val -Folder $Folder }
            else { throw "character $val isn't in anims/pixellab.json; pass -Folder <Name> to add it" }
        }
    } else {
        $problem = Test-ResourceId $id $man
        if ($problem) { throw $problem }
        $props = $true
        Write-Host "prop $id (props/pixellab.json)"
    }
}
if ($props -and $PSCmdlet.ShouldProcess('props/pixellab.json', 'fetch_pixellab')) { & (Join-Path $PSScriptRoot 'fetch_pixellab.ps1') }

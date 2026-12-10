<#
.SYNOPSIS
  Helpers for level generators (tools/gen_<level>.ps1). Dot-source it:  . "$PSScriptRoot/level_kit.ps1"

  A level is never hand-edited: a gen script places props from props/catalog.json at scale 1 and writes
  the .tscn (docs/props-pipeline.md, "Generating a level"). Collision boxes come from the art through
  props/collision.json (docs/collision.spec.md), never from typed numbers.

  A minimal generator:

      param([string] $Project = (Split-Path -Parent $PSScriptRoot))
      $ErrorActionPreference = 'Stop'
      . "$PSScriptRoot/level_kit.ps1"
      New-Level $Project
      Add-NodeGroup 'Props'
      Add-Prop 'fixtures/crate#0' 120 40 'Props' -Solid      # origin = where it touches the ground
      Add-Script 'res://levels/door.gd' 'door'                # optional ext_resource scripts for -Extra
      Save-Level 'levels/yard.tscn' 'Yard'

  Add-Prop <cat/name#frame> x y [parent] [-Solid] [-Z n] [-Region x,y,w,h] [-Type T] [-Extra "prop = value"]
  Add-Box  <node path> x y w h        (a RectangleShape2D under a body, for things with no sprite: bounds)
  Add-NodeGroup <name> [parent]       (a y-sorted Node2D)
  Add-Line <text>                     (raw .tscn lines, for nodes the kit has no helper for)
#>

. "$PSScriptRoot/collision.ps1"     # Get-PropBox: collision measured from the art
$script:LvInv = [Globalization.CultureInfo]::InvariantCulture
function Format-Num([double] $v) { $v.ToString('0.###', $script:LvInv) }

function New-Level([string] $Project) {
    $script:LvProject = $Project
    $script:LvCatalog = Get-Content (Join-Path $Project 'props/catalog.json') -Raw | ConvertFrom-Json
    $script:LvTextures = [ordered]@{}     # res path -> id
    $script:LvScripts = [ordered]@{}      # res path -> id
    $script:LvSubs = [Text.StringBuilder]::new()
    $script:LvNodes = [Text.StringBuilder]::new()
    $script:LvSubN = 0
    $script:LvNames = @{}
}

function Get-LevelCatalog { $script:LvCatalog }

function Get-TexId([string] $key) {
    $e = $script:LvCatalog.$key
    if (-not $e) { throw "no catalog entry $key (props/catalog.json)" }
    if (-not $script:LvTextures.Contains($e.sheet)) { $script:LvTextures[$e.sheet] = "t$($script:LvTextures.Count + 1)" }
    $script:LvTextures[$e.sheet]
}

## An ext_resource Script the -Extra lines can use as ExtResource("<id>").
function Add-Script([string] $resPath, [string] $id) { $script:LvScripts[$resPath] = $id }

function Get-UniqueName([string] $base) {
    $n = $base -replace '[^A-Za-z0-9_]', ''
    if ($script:LvNames.ContainsKey($n)) { $script:LvNames[$n]++; $n = "${n}_$($script:LvNames[$n])" } else { $script:LvNames[$n] = 1 }
    $n
}

function Add-Line([string] $s) { [void]$script:LvNodes.AppendLine($s) }

function Add-NodeGroup([string] $name, [string] $parent = '.') {
    Add-Line "[node name=`"$name`" type=`"Node2D`" parent=`"$parent`"]`ny_sort_enabled = true`n"
}

## A prop from the catalog, anchored at its base (offset = (0, -frame_height/2)), at scale 1.
function Add-Prop([string] $ref, [double] $x, [double] $y, [string] $parent = '.', [switch] $Solid, [int] $Z = 0,
                  [string] $Extra = '', [string] $Type = '', [double[]] $Region) {
    $folder, $frame = $ref -split '#'; $frame = [int]$frame
    $id = Get-TexId $folder
    $e = $script:LvCatalog.$folder
    $h = if ($Region) { $Region[3] } else { $e.frame_height }
    $name = Get-UniqueName (($folder -split '/')[-1] + "_$frame")
    $type = if ($Type) { $Type } elseif ($Solid) { 'StaticBody2D' } else { 'Node2D' }
    Add-Line "[node name=`"$name`" type=`"$type`" parent=`"$parent`"]"
    Add-Line "position = Vector2($(Format-Num $x), $(Format-Num $y))"
    if ($Solid) { Add-Line "collision_layer = 1`ncollision_mask = 0" }
    if ($Z) { Add-Line "z_index = $Z" }
    if ($Extra) { Add-Line $Extra }
    Add-Line ''
    $path = if ($parent -eq '.') { $name } else { "$parent/$name" }
    Add-Line "[node name=`"Sprite2D`" type=`"Sprite2D`" parent=`"$path`"]"
    Add-Line "texture = ExtResource(`"$id`")"
    if ($e.frames -gt 1) { Add-Line "hframes = $($e.frames)`nframe = $frame" }
    if ($Region) { Add-Line "region_enabled = true`nregion_rect = Rect2($(($Region | ForEach-Object { Format-Num $_ }) -join ', '))" }
    Add-Line "offset = Vector2(0, $(Format-Num (-$h / 2)))"
    Add-Line ''
    if ($Solid) { $b = Get-PropBox $script:LvCatalog $folder $frame; Add-Box $path $b.X $b.Y $b.W $b.H }
    $path
}

function Add-Box([string] $path, [double] $x, [double] $y, [double] $w, [double] $h) {
    $script:LvSubN++
    $n = $script:LvSubN
    [void]$script:LvSubs.AppendLine("[sub_resource type=`"RectangleShape2D`" id=`"s$n`"]`nsize = Vector2($(Format-Num $w), $(Format-Num $h))`n")
    Add-Line "[node name=`"CollisionShape2D$n`" type=`"CollisionShape2D`" parent=`"$path`"]"
    Add-Line "position = Vector2($(Format-Num $x), $(Format-Num $y))"
    Add-Line "shape = SubResource(`"s$n`")"
    Add-Line ''
}

## Write the scene: a y-sorted Node2D root named $rootName with everything added since New-Level.
function Save-Level([string] $relPath, [string] $rootName) {
    $sb = [Text.StringBuilder]::new()
    [void]$sb.AppendLine('[gd_scene format=3]').AppendLine()
    foreach ($p in $script:LvScripts.Keys) { [void]$sb.AppendLine("[ext_resource type=`"Script`" path=`"$p`" id=`"$($script:LvScripts[$p])`"]") }
    foreach ($p in $script:LvTextures.Keys) { [void]$sb.AppendLine("[ext_resource type=`"Texture2D`" path=`"$p`" id=`"$($script:LvTextures[$p])`"]") }
    [void]$sb.AppendLine()
    [void]$sb.Append($script:LvSubs.ToString())
    [void]$sb.AppendLine("[node name=`"$rootName`" type=`"Node2D`"]`ny_sort_enabled = true`n")
    [void]$sb.Append($script:LvNodes.ToString())
    $out = Join-Path $script:LvProject $relPath
    New-Item -ItemType Directory -Force (Split-Path $out) | Out-Null
    [IO.File]::WriteAllText($out, $sb.ToString(), [Text.UTF8Encoding]::new($false))
    "wrote $relPath : $($script:LvTextures.Count) textures, $($script:LvSubN) shapes"
}

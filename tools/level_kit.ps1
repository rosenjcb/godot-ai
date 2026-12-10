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
      Add-ExtResource 'Script' 'res://levels/door.gd' 'door'      # fixed resources, written first
      Add-NodeGroup 'Props'
      Add-Prop 'fixtures/crate#0' 120 40 'Props' -Solid           # origin = where it touches the ground
      Add-Prop 'fixtures/door#0' 300 0 'Props' -Extra 'script = ExtResource("door")'
      Save-Level 'levels/yard.tscn' 'Yard'

  Nodes
    Add-Prop <cat/name#frame> x y [parent] [-Solid] [-Z n] [-Region x,y,w,h] [-Scale s] [-Type T] [-Extra "prop = value"]
               a Sprite2D anchored at its base, in a Node2D (or StaticBody2D with -Solid, or -Type);
               with -Type the caller sets any collision layers (in -Extra or in the node's script)
    Get-LastProp                      the node path of the last Add-Prop (to add children to it)
    Add-Box <node path> x y w h       a RectangleShape2D under a body (bounds, things with no sprite)
    Add-RectShape w h                 a RectangleShape2D sub-resource; returns its id for SubResource("<id>")
    Add-Group <name> [parent] [-YSort] / Add-NodeGroup <name> [parent] (a y-sorted Node2D)
    Add-Line <text>                   raw .tscn lines, for nodes the kit has no helper for
  Resources
    Add-ExtResource <type> <res path> <id>       fixed ext_resources, written first, in order
    Get-ResourceId <res path> [type] [prefix]    an ext_resource added on first use (textures, instanced scenes)
    Get-TexId <cat/name>                         the sheet texture of a catalog key
  Write
    Save-Level <rel path> <root name> [-Groups 'level',...] [-NoYSort]
#>

. "$PSScriptRoot/collision.ps1"     # Get-PropBox: collision measured from the art
$script:LvInv = [Globalization.CultureInfo]::InvariantCulture
function Format-Num([double] $v) { $v.ToString('0.###', $script:LvInv) }

function New-Level([string] $Project) {
    $script:LvProject = $Project
    $script:LvCatalog = Get-Content (Join-Path $Project 'props/catalog.json') -Raw | ConvertFrom-Json
    $script:LvFixed = [Collections.Generic.List[string]]::new()   # fixed ext_resource lines
    $script:LvRes = [ordered]@{}          # res path -> @{ Id; Type } (added on first use)
    $script:LvSubs = [Text.StringBuilder]::new()
    $script:LvNodes = [Text.StringBuilder]::new()
    $script:LvSubN = 0
    $script:LvNames = @{}
    $script:LvLast = ''
}

function Get-LevelCatalog { $script:LvCatalog }

function Add-ExtResource([string] $type, [string] $resPath, [string] $id) {
    $script:LvFixed.Add("[ext_resource type=`"$type`" path=`"$resPath`" id=`"$id`"]")
}

function Get-ResourceId([string] $resPath, [string] $type = '', [string] $prefix = 'r') {
    if (-not $script:LvRes.Contains($resPath)) {
        if (-not $type) { $type = if ($resPath.EndsWith('.tscn')) { 'PackedScene' } else { 'Texture2D' } }
        $script:LvRes[$resPath] = @{ Id = "$prefix$($script:LvRes.Count + 1)"; Type = $type }
    }
    $script:LvRes[$resPath].Id
}

function Get-TexId([string] $key) {
    $e = $script:LvCatalog.$key
    if (-not $e) { throw "no catalog entry $key (props/catalog.json)" }
    Get-ResourceId $e.sheet 'Texture2D' 't'
}

function Get-UniqueName([string] $base) {
    $n = $base -replace '[^A-Za-z0-9_]', ''
    if ($script:LvNames.ContainsKey($n)) { $script:LvNames[$n]++; $n = "${n}_$($script:LvNames[$n])" } else { $script:LvNames[$n] = 1 }
    $n
}

function Add-Line([string] $s) { [void]$script:LvNodes.AppendLine($s) }

function Add-Group([string] $name, [string] $parent = '.', [switch] $YSort) {
    Add-Line "[node name=`"$name`" type=`"Node2D`" parent=`"$parent`"]"
    if ($YSort) { Add-Line 'y_sort_enabled = true' }
    Add-Line ''
}

function Add-NodeGroup([string] $name, [string] $parent = '.') { Add-Group $name $parent -YSort }

## A prop from the catalog, anchored at its base (offset = (0, -frame_height/2)), at scale 1.
function Add-Prop([string] $ref, [double] $x, [double] $y, [string] $parent = '.', [switch] $Solid, [int] $Z = 0,
                  [string] $Extra = '', [string] $Type = '', [double[]] $Region, [double] $Scale = 1) {
    $folder, $frame = $ref -split '#'; $frame = [int]$frame
    $id = Get-TexId $folder
    $e = $script:LvCatalog.$folder
    $h = if ($Region) { $Region[3] } else { $e.frame_height }
    $name = Get-UniqueName (($folder -split '/')[-1] + "_$frame")
    $nodeType = if ($Type) { $Type } elseif ($Solid) { 'StaticBody2D' } else { 'Node2D' }   # not $type: PowerShell names ignore case
    Add-Line "[node name=`"$name`" type=`"$nodeType`" parent=`"$parent`"]"
    Add-Line "position = Vector2($(Format-Num $x), $(Format-Num $y))"
    if ($Solid -and -not $Type) { Add-Line "collision_layer = 1`ncollision_mask = 0" }
    if ($Z) { Add-Line "z_index = $Z" }
    if ($Extra) { Add-Line $Extra }
    Add-Line ''
    $path = if ($parent -eq '.') { $name } else { "$parent/$name" }
    Add-Line "[node name=`"Sprite2D`" type=`"Sprite2D`" parent=`"$path`"]"
    if ($Scale -ne 1) { Add-Line "scale = Vector2($(Format-Num $Scale), $(Format-Num $Scale))" }
    Add-Line "texture = ExtResource(`"$id`")"
    if ($e.frames -gt 1) { Add-Line "hframes = $($e.frames)`nframe = $frame" }
    if ($Region) { Add-Line "region_enabled = true`nregion_rect = Rect2($(($Region | ForEach-Object { Format-Num $_ }) -join ', '))" }
    Add-Line "offset = Vector2(0, $(Format-Num (-$h / 2)))"
    Add-Line ''
    $script:LvLast = $path
    if ($Solid) { $b = Get-PropBox $script:LvCatalog $folder $frame; Add-Box $path $b.X $b.Y $b.W $b.H }
}

function Get-LastProp { $script:LvLast }

function Add-RectShape([double] $w, [double] $h) {
    $script:LvSubN++
    $id = "s$($script:LvSubN)"
    [void]$script:LvSubs.AppendLine("[sub_resource type=`"RectangleShape2D`" id=`"$id`"]`nsize = Vector2($(Format-Num $w), $(Format-Num $h))`n")
    $id
}

function Add-Box([string] $path, [double] $x, [double] $y, [double] $w, [double] $h) {
    $id = Add-RectShape $w $h
    Add-Line "[node name=`"CollisionShape2D$($script:LvSubN)`" type=`"CollisionShape2D`" parent=`"$path`"]"
    Add-Line "position = Vector2($(Format-Num $x), $(Format-Num $y))"
    Add-Line "shape = SubResource(`"$id`")"
    Add-Line ''
}

## Write the scene: a Node2D root (y-sorted unless -NoYSort) with everything added since New-Level.
function Save-Level([string] $relPath, [string] $rootName, [string[]] $Groups = @(), [switch] $NoYSort) {
    $sb = [Text.StringBuilder]::new()
    [void]$sb.AppendLine('[gd_scene format=3]').AppendLine()
    foreach ($l in $script:LvFixed) { [void]$sb.AppendLine($l) }
    foreach ($p in $script:LvRes.Keys) { $r = $script:LvRes[$p]; [void]$sb.AppendLine("[ext_resource type=`"$($r.Type)`" path=`"$p`" id=`"$($r.Id)`"]") }
    [void]$sb.AppendLine()
    [void]$sb.Append($script:LvSubs.ToString())
    $g = if ($Groups) { ' groups=[' + (($Groups | ForEach-Object { "`"$_`"" }) -join ', ') + ']' } else { '' }
    $root = "[node name=`"$rootName`" type=`"Node2D`"$g]"
    if (-not $NoYSort) { $root += "`ny_sort_enabled = true" }
    [void]$sb.AppendLine("$root`n")
    [void]$sb.Append($script:LvNodes.ToString())
    $out = Join-Path $script:LvProject $relPath
    New-Item -ItemType Directory -Force (Split-Path $out) | Out-Null
    [IO.File]::WriteAllText($out, $sb.ToString(), [Text.UTF8Encoding]::new($false))
    "wrote $relPath : $($script:LvRes.Count) resources, $($script:LvSubN) shapes"
}

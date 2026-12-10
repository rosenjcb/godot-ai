<#
.SYNOPSIS
  INTERNAL STEP: tools/fetch_character.ps1 calls this with the PixelLab ZIP and the manifest's renames.
  Unzips a character ZIP (or extracted folder) into anims/<folder>/, builds its SpriteFrames and
  reports the sprite anchor and any direction gaps.

.EXAMPLE
  ./tools/import_character.ps1 -Source .cache/pixellab/characters/<id>.zip -Rename @{ walk8 = 'Walk' } -Force
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $Source,   # .zip or folder containing metadata.json
    [string] $AnimsDir = 'anims',
    [double] $Fps = 10,
    [hashtable] $Rename = @{},                 # export anim name -> short name, e.g. @{ 'Falls_down_left_to_his' = 'Fall' }
    [string] $Name,                           # anims/<Name> instead of PixelLab's folder name (one-state ZIPs)
    [switch] $Force                            # overwrite an existing anims/<folder>
)

$ErrorActionPreference = 'Stop'
$tools = $PSScriptRoot
$src = (Resolve-Path $Source).Path

# Extract zips into a fresh temp dir (never into the project directly).
$tmp = $null
if ($src -like '*.zip') {
    $tmp = Join-Path ([IO.Path]::GetTempPath()) ("charimport_" + [guid]::NewGuid().ToString('N'))
    Expand-Archive -LiteralPath $src -DestinationPath $tmp
    $src = $tmp
}

try {
    $metaFile = Get-ChildItem $src -Recurse -Filter metadata.json | Select-Object -First 1
    if (-not $metaFile) { throw "No metadata.json in $Source" }
    $meta = Get-Content $metaFile.FullName -Raw | ConvertFrom-Json
    $states = @($meta.states)
    if (-not $states) { throw "metadata.json has no states[]" }

    foreach ($state in $states) {
        $folder = $state.folder
        # Manifest paths are relative to the parent of <folder>. The character data is either in
        # <metaDir>/<folder>/ or directly next to metadata.json.
        $metaDir = $metaFile.DirectoryName
        $charSrc = @((Join-Path $metaDir $folder), $metaDir) |
            Where-Object { (Test-Path (Join-Path $_ 'rotations')) -or (Test-Path (Join-Path $_ 'animations')) } |
            Select-Object -First 1
        if (-not $charSrc) { throw "Can't find rotations/ or animations/ for '$folder' in $Source" }

        $dest = Join-Path $AnimsDir $(if ($Name) { $Name } else { $folder })
        if (Test-Path $dest) {
            if (-not $Force) { throw "$dest already exists. Use -Force to overwrite (or pull it with tools/fetch_character.ps1)." }
        }
        New-Item -ItemType Directory -Force $dest | Out-Null
        foreach ($sub in 'rotations', 'animations') {
            $p = Join-Path $charSrc $sub
            if (Test-Path $p) { Copy-Item $p $dest -Recurse -Force }
        }
        Copy-Item $metaFile.FullName (Join-Path $dest 'metadata.json') -Force

        # Generator anim names are the prompt, truncated (e.g. "Falls_down_left_to_his_hands_and_knees_and_starts").
        # -Rename gives them short names; the folder name becomes the Godot animation name.
        foreach ($old in $Rename.Keys) {
            $from = Join-Path $dest "animations/$old"
            $to   = Join-Path $dest "animations/$($Rename[$old])"
            if (-not (Test-Path $from)) { Write-Warning "Rename: no animation folder '$old'"; continue }
            if ($old -ieq $Rename[$old]) {
                # Case-only rename (run -> Run): Windows paths ignore case, so go through a temp name.
                $tmpName = "$from.__rename"
                Move-Item $from $tmpName
                Move-Item $tmpName $to
            } elseif (Test-Path $to) {
                # Replaces an older animation of that name (e.g. a redone walk). Merge file by file so Godot's
                # .import files for frames that come back keep their uids; the old frames go first.
                Get-ChildItem $to -Recurse -File | Where-Object { $_.Name -notlike '*.import' } | Remove-Item -Force
                foreach ($file in Get-ChildItem $from -Recurse -File) {
                    $target = Join-Path $to ([IO.Path]::GetRelativePath($from, $file.FullName))
                    New-Item -ItemType Directory -Force (Split-Path $target) | Out-Null
                    Move-Item $file.FullName $target -Force
                }
                Remove-Item $from -Recurse -Force
                Get-ChildItem $to -Recurse -File -Filter *.png.import | Where-Object { -not (Test-Path ($_.FullName -replace '\.import$', '')) } | Remove-Item -Force
            } else {
                Move-Item $from $to
            }
            Write-Host "Renamed animation $old -> $($Rename[$old])"
        }
        $longNames = Get-ChildItem (Join-Path $dest 'animations') -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name.Length -gt 20 }
        foreach ($l in $longNames) { Write-Warning "Long animation name '$($l.Name)'. Consider re-running with -Rename @{ '$($l.Name)' = 'Short' } -Force" }

        $c = $state.character
        Write-Host "`n== $($c.name) -> $dest  ($($c.size.width)x$($c.size.height), $($c.directions) dirs, view: $($c.view))"
        & (Join-Path $tools 'build_spriteframes.ps1') -Character $dest -Fps $Fps
        $anchor = & (Join-Path $tools 'measure_anchor.ps1') -Character $dest | Select-Object -Last 1

        $missing = @()
        # From the folders on disk, not metadata.json: the manifest still lists anims that -Rename replaced.
        foreach ($animDir in Get-ChildItem (Join-Path $dest 'animations') -Directory -ErrorAction SilentlyContinue) {
            $have = @(Get-ChildItem $animDir.FullName -Directory | Where-Object { Get-ChildItem $_.FullName -Filter 'frame_*.png' } | ForEach-Object Name)
            $lack = @('south','south-east','east','north-east','north','north-west','west','south-west') | Where-Object { $have -notcontains $_ }
            if ($lack) { $missing += "  $($animDir.Name): missing $($lack -join ', ')" }
        }
        if ($missing) { Write-Host "Direction gaps (the code falls back; fill them with animate_character + animation_group_id):"; $missing | Write-Host }
        Write-Host "Use: sprite_frames = $(Join-Path $dest 'sprite_frames.tres'), AnimatedSprite2D offset = Vector2(0, $($anchor.OffsetY))"
    }
} finally {
    if ($tmp) { Remove-Item $tmp -Recurse -Force }
}

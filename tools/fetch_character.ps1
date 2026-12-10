<#
.SYNOPSIS
  THE way characters get into the game: pull PixelLab characters listed in anims/pixellab.json.

  anims/pixellab.json (committed) records every PixelLab character the game uses:
      { "<folder>": { "id": "<character uuid>", "used_by": "<scene>", "offset_y": -57,
                      "rename": { "<PixelLab anim folder>": "<Godot anim name>" } } }
  <folder> is anims/<folder>/ (PixelLab's folder name for the character: its name, truncated).
  "rename" maps PixelLab animation folders (custom animations are named after the prompt) to the short
  names the code plays: Walk, Run, Attack, Attack2, Fall, ... (lowercased in Godot: walk_east, ...).
  A rename onto a name the ZIP already has replaces that animation (used to swap in a redone animation).

  For each character it downloads the ZIP (/mcp/characters/<id>/download, no auth; cache:
  .cache/pixellab/characters/<id>.zip), wipes anims/<folder>/rotations + animations (a clean copy of what
  PixelLab has now), and runs import_character.ps1, which builds sprite_frames.tres.

.EXAMPLE
  ./tools/fetch_character.ps1                                   # re-pull every character in the manifest
  ./tools/fetch_character.ps1 -Folder Hero      # just one
  ./tools/fetch_character.ps1 -Id <uuid> [-Folder Name] -Rename @{ 'Long_prompt_name' = 'Fall' } -UsedBy characters/enemies/x.tscn
                                                                # add a new character to the manifest, then pull it
  ./tools/fetch_character.ps1 -Folder X -Cached                 # reuse the cached ZIP (no download)
#>
[CmdletBinding()]
param(
    [string] $Folder,
    [string] $Id,                       # new character: record it (folder name comes from the ZIP)
    [hashtable] $Rename = @{},          # with -Id: merged into the entry's rename map
    [string] $UsedBy = '',
    [switch] $Cached,
    [string] $Manifest = 'anims/pixellab.json',
    [string] $Cache = '.cache/pixellab/characters'
)

$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Split-Path -Parent $here
Push-Location $root
try {
    $man = [ordered]@{}
    if (Test-Path $Manifest) { foreach ($p in (Get-Content $Manifest -Raw | ConvertFrom-Json).PSObject.Properties) { $man[$p.Name] = $p.Value } }
    New-Item -ItemType Directory -Force $Cache | Out-Null

    function Get-CharacterZip([string] $cid) {
        $zip = Join-Path $Cache "$cid.zip"
        if (-not ($Cached -and (Test-Path $zip))) {
            Write-Host "  download character $cid"
            Invoke-WebRequest "https://api.pixellab.ai/mcp/characters/$cid/download" -OutFile $zip -MaximumRetryCount 3 -RetryIntervalSec 10
        }
        $sig = [IO.File]::ReadAllBytes($zip)[0..1]
        if ($sig[0] -ne 0x50 -or $sig[1] -ne 0x4B) { throw "Character $cid download is not a ZIP (still generating? a 423 means wait and retry)" }
        return $zip
    }

    if ($Id) {
        $zip = Get-CharacterZip $Id
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        $z = [IO.Compression.ZipFile]::OpenRead((Resolve-Path $zip))
        try {
            $entry = $z.Entries | Where-Object FullName -eq 'metadata.json' | Select-Object -First 1
            $meta = [IO.StreamReader]::new($entry.Open()).ReadToEnd() | ConvertFrom-Json
        } finally { $z.Dispose() }
        # -Folder names it; otherwise PixelLab's folder name. v3 characters all come as "Idle", so a
        # name already taken by another character is an error rather than a silent overwrite.
        $newFolder = if ($Folder) { $Folder } else { @($meta.states)[0].folder }
        if ($man.Contains($newFolder) -and $man[$newFolder].id -ne $Id) {
            throw "anims/$newFolder already belongs to character $($man[$newFolder].id). Pass -Folder <Name> for this one."
        }
        $e = if ($man.Contains($newFolder)) { $man[$newFolder] } else { [pscustomobject][ordered]@{ id = $Id; used_by = $UsedBy; offset_y = $null; rename = [pscustomobject]@{} } }
        foreach ($k in $Rename.Keys) { $e.rename | Add-Member -Force NoteProperty $k $Rename[$k] }
        if ($UsedBy) { $e.used_by = $UsedBy }
        $man[$newFolder] = $e
        $sorted = [ordered]@{}; foreach ($k in $man.Keys | Sort-Object) { $sorted[$k] = $man[$k] }
        $sorted | ConvertTo-Json -Depth 5 | Set-Content -Encoding utf8 $Manifest
        $man = $sorted
        $Folder = $newFolder
        $Cached = $true                    # just downloaded it
        Write-Host "Recorded $newFolder ($Id) in $Manifest"
    }

    $todo = if ($Folder) { @($Folder) } else { @($man.Keys) }
    foreach ($f in $todo) {
        if (-not $man.Contains($f)) { throw "'$f' is not in $Manifest (add it with -Id)" }
        $e = $man[$f]
        Write-Host "`n### $f  ($($e.id))"
        $zip = Get-CharacterZip $e.id
        $dest = Join-Path 'anims' $f
        # Clean copy of what PixelLab has now: drop the old PNGs, but keep Godot's .import files for the
        # PNGs that come back (same path -> same uid, no churn). Orphaned .import files go afterwards.
        $subs = 'rotations', 'animations' | ForEach-Object { Join-Path $dest $_ } | Where-Object { Test-Path $_ }
        $subs | ForEach-Object { Get-ChildItem $_ -Recurse -File -Filter *.png | Remove-Item -Force }
        $ren = @{}; if ($e.rename) { foreach ($p in $e.rename.PSObject.Properties) { $ren[$p.Name] = $p.Value } }
        & (Join-Path $here 'import_character.ps1') -Source $zip -Name $f -Rename $ren -Force
        foreach ($s in $subs) {
            Get-ChildItem $s -Recurse -File -Filter *.png.import | Where-Object { -not (Test-Path ($_.FullName -replace '\.import$', '')) } | Remove-Item -Force
            Get-ChildItem $s -Recurse -Directory | Sort-Object { $_.FullName.Length } -Descending |
                Where-Object { -not (Get-ChildItem $_.FullName -Force) } | Remove-Item -Force
        }
        if ($null -ne $e.offset_y) { Write-Host "Scene offset in $Manifest : Vector2(0, $($e.offset_y))  (used by $($e.used_by)). Keep it unless the walk/idle feet moved." }
    }
} finally { Pop-Location }

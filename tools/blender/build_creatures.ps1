<#
.SYNOPSIS
  Regenerates all PediatricVR creatures with Blender (headless) into Assets/Models/Generated.

.EXAMPLE
  ./tools/blender/build_creatures.ps1
  ./tools/blender/build_creatures.ps1 -PreviewDir C:\Temp\pvr_previews -Only clownfish

.NOTES
  After a rebuild, open Unity (or run the batch setup) so the models reimport, then run the
  EditMode tests in Assets/Tests/Editor. Blender preview renders go to -PreviewDir (default: %TEMP%).
#>
param(
    [string]$Blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe",
    [string]$PreviewDir = (Join-Path $env:TEMP "PediatricVR_Previews"),
    [string[]]$Only = @()
)

$ErrorActionPreference = "Stop"
$here    = Split-Path -Parent $MyInvocation.MyCommand.Path
$project = Resolve-Path (Join-Path $here "..\..")
$out     = Join-Path $project "Assets\Models\Generated"

if (-not (Test-Path $Blender)) { throw "Blender not found at '$Blender'. Pass -Blender <path>." }

# Every creature script in this folder except helper modules (pvr_common.py, *_helpers.py).
$scripts = Get-ChildItem $here -Filter *.py | Where-Object { $_.Name -ne "pvr_common.py" -and $_.BaseName -notlike "*_helpers" }
if ($Only.Count -gt 0) { $scripts = $scripts | Where-Object { $Only -contains $_.BaseName } }
if (-not $scripts) { throw "No creature scripts selected." }

$failed = @()
foreach ($s in $scripts) {
    Write-Host "== $($s.BaseName)"
    $log = & $Blender -b --factory-startup -P $s.FullName -- $out $PreviewDir 2>&1
    $log | Select-String -Pattern "CREATURE\||DONE\||Error|Traceback|Warning" | ForEach-Object { Write-Host "   $_" }
    if ($LASTEXITCODE -ne 0 -or -not ($log -match "DONE\|")) { $failed += $s.BaseName }
}

if ($failed) { throw "Failed: $($failed -join ', ')" }
Write-Host "Models: $out"
Write-Host "Previews: $PreviewDir"

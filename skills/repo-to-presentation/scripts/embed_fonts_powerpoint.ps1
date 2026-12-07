<#
.SYNOPSIS
  Save a copy of a .pptx with its fonts embedded, using PowerPoint itself (Windows).

.DESCRIPTION
  PowerPoint stores embedded fonts as EOT (Embedded OpenType) parts, subset and
  compressed. Hand-built embedding (writing font bytes into the zip) is not reliable:
  in a December 2026 test PowerPoint marked such fonts as embedded but still rendered
  and exported a substitute. Letting PowerPoint embed is the dependable route.

  Requirements: Windows, desktop PowerPoint, and the deck's fonts INSTALLED on this
  machine as static fonts (cut them from a variable font with instance_font.py first).
  Only fonts whose licence allows embedding are embedded (OFL and Apache fonts do).

.PARAMETER In
  Input .pptx.
.PARAMETER Out
  Output .pptx (a new file).
.PARAMETER DryRun
  Only list the fonts PowerPoint sees and whether each can be embedded.

.EXAMPLE
  powershell -File embed_fonts_powerpoint.ps1 -In deck.pptx -Out deck.embedded.pptx
#>
param(
  [Parameter(Mandatory = $true)][string]$In,
  [string]$Out,
  [switch]$DryRun
)
$ErrorActionPreference = "Stop"
$inPath = (Resolve-Path $In).Path
if (-not $DryRun) {
  if (-not $Out) { throw "Give -Out (a new file) or use -DryRun." }
  $outPath = [System.IO.Path]::GetFullPath($Out)
  if ($outPath -eq $inPath) { throw "-Out must be a new file." }
}
$ppt = New-Object -ComObject PowerPoint.Application
try {
  $p = $ppt.Presentations.Open($inPath, $true, $false, $false)   # read-only, no window
  foreach ($f in $p.Fonts) {
    "{0,-28} embeddable={1}" -f $f.Name, [bool]$f.Embeddable
  }
  if (-not $DryRun) {
    $p.SaveAs($outPath, 24, -1)    # 24 = ppSaveAsOpenXMLPresentation, -1 = embed TrueType fonts
    "wrote $outPath"
  }
  $p.Close()
} finally {
  $ppt.Quit()
  [System.Runtime.InteropServices.Marshal]::ReleaseComObject($ppt) | Out-Null
}

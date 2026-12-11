# Export every slide of a deck as a 1920x1080 PNG (needs Microsoft PowerPoint).
# Usage: export_slides.ps1 [-DeckName GHS-Pitch-Deck.pptx] [-OutFolder slides]
param([string]$DeckName = "GHS-Pitch-Deck.pptx", [string]$OutFolder = "slides")
$deck = Join-Path (Join-Path $PSScriptRoot "..\docs\presentation") $DeckName
$out = Join-Path $PSScriptRoot ("demo\" + $OutFolder)
New-Item -ItemType Directory -Force $out | Out-Null
$ppt = New-Object -ComObject PowerPoint.Application
$pres = $ppt.Presentations.Open($deck, $true, $false, $false)
foreach ($slide in $pres.Slides) {
    $slide.Export((Join-Path $out ("slide{0:00}.png" -f $slide.SlideIndex)), "PNG", 1920, 1080)
}
$pres.Close()
$ppt.Quit()
Get-ChildItem $out | Select-Object Name, Length

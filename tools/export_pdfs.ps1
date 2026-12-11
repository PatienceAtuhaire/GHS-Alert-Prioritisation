# Export the report, proposal and both presentations to PDF next to the originals (needs Microsoft Word and PowerPoint).
# The report PDF gets clickable bookmarks for every heading. Usage: tools\export_pdfs.ps1 [-Root <repo folder>]
param([string]$Root = (Join-Path $PSScriptRoot ".."))
$docs = Join-Path (Resolve-Path $Root) "docs"
$word = New-Object -ComObject Word.Application
foreach ($f in "report\GHS-Alert-Prioritisation-Project-Report", "proposal\GHS-Alert-Prioritisation-Project-Proposal") {
    $doc = $word.Documents.Open("$docs\$f.docx", $false, $true)
    $doc.ExportAsFixedFormat("$docs\$f.pdf", 17, $false, 0, 0, 1, 1, 0, $true, $true, 1)   # last 1 = bookmarks from headings
    $doc.Close($false)
}
$word.Quit()
$ppt = New-Object -ComObject PowerPoint.Application
foreach ($f in "GHS-Course-Presentation-Atuhaire-Patience", "GHS-Pitch-Deck") {
    $p = $ppt.Presentations.Open("$docs\presentation\$f.pptx", $true, $false, $false)
    $p.SaveAs("$docs\presentation\$f.pdf", 32); $p.Close()
}
$ppt.Quit()

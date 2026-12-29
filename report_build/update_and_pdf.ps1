$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$docx = (Get-ChildItem -LiteralPath $root -Filter *.docx | Select-Object -First 1).FullName
$pdf  = Join-Path $PSScriptRoot "preview.pdf"
Write-Output "DOCX=$docx"

$word = New-Object -ComObject Word.Application
$word.Visible = $true
$word.DisplayAlerts = 0
$word.AutomationSecurity = 3
try {
    $doc = $word.Documents.Open($docx, $false, $false, $false)

    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }

    foreach ($story in $doc.StoryRanges) {
        $r = $story
        while ($r -ne $null) {
            $r.Fields.Update() | Out-Null
            $r = $r.NextStoryRange
        }
    }

    $doc.Repaginate()
    $doc.Save()
    $doc.ExportAsFixedFormat($pdf, 17)
    $pages = $doc.ComputeStatistics(2)
    $words = $doc.ComputeStatistics(0)
    Write-Output "PAGES=$pages WORDS=$words"
    $doc.Close($true)
} finally {
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
Write-Output "PDF=$pdf"

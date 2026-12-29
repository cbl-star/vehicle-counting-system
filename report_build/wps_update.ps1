$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$docx = (Get-ChildItem -LiteralPath $root -Filter *.docx | Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
$pdf  = Join-Path $PSScriptRoot "preview.pdf"
Write-Output ("DOCX=" + $docx)

$app = $null
$attached = $false
foreach ($progid in @("KWPS.Application", "WPS.Application")) {
    try {
        $app = [Runtime.InteropServices.Marshal]::GetActiveObject($progid)
        $attached = $true
        Write-Output ("ATTACHED=" + $progid)
        break
    } catch {
        try {
            $app = New-Object -ComObject $progid
            Write-Output ("CREATED=" + $progid)
            break
        } catch {
            Write-Output ("FAIL=" + $progid + " : " + $_.Exception.Message)
        }
    }
}
if ($null -eq $app) { Write-Output "NO_COM"; exit 2 }

try {
    try { $app.Visible = $false } catch {}
    try { $app.DisplayAlerts = 0 } catch {}

    $opened = $false
    $doc = $null
    foreach ($d in $app.Documents) {
        if ($d.FullName -eq $docx) { $doc = $d; Write-Output "ALREADY_OPEN"; break }
    }
    if ($null -eq $doc) {
        $doc = $app.Documents.Open($docx, $false, $false, $false)
        $opened = $true
        Write-Output "OPENED"
    }

    $n = $doc.TablesOfContents.Count
    Write-Output ("TOC_COUNT=" + $n)
    for ($i = 1; $i -le $n; $i++) { $doc.TablesOfContents.Item($i).Update() }
    try { $doc.Fields.Update() | Out-Null } catch { Write-Output ("FIELDS_WARN=" + $_.Exception.Message) }
    try { $doc.Repaginate() } catch {}

    $pages = $doc.ComputeStatistics(2)
    Write-Output ("PAGES=" + $pages)
    $doc.Save()
    Write-Output "SAVED"

    try {
        $doc.ExportAsFixedFormat($pdf, 17)
        Write-Output "PDF_EXPORTED"
    } catch {
        Write-Output ("EXPORT_WARN=" + $_.Exception.Message)
        $doc.SaveAs2($pdf, 17)
        Write-Output "PDF_SAVEDAS"
    }

    if ($opened) { $doc.Close($true) }
    Write-Output "DONE"
} finally {
    if (-not $attached) {
        try { $app.Quit() } catch {}
    }
    [Runtime.InteropServices.Marshal]::ReleaseComObject($app) | Out-Null
}

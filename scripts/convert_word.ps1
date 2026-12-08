# Run from Windows with desktop Microsoft Word available.
[CmdletBinding()]
param([string]$Report = (Join-Path $PSScriptRoot '..\docs\Week_2_Logistics_EDA_Report.docx'))
$ErrorActionPreference = 'Stop'
$source = (Get-Item -LiteralPath $Report).FullName
$legacy = [System.IO.Path]::ChangeExtension($source,'.doc')
if (Test-Path -LiteralPath $legacy) {
    throw 'Move the previous legacy copy before converting again.'
}
$word = New-Object -ComObject Word.Application
$ownsInstance = $word.Documents.Count -eq 0
$activeReport = $null
try {
    if ($ownsInstance) { $word.Visible = $false; $word.DisplayAlerts = 0 }
    $activeReport = $word.Documents.Open($source,$false,$false,$false)
    if ($activeReport.ReadOnly) { throw 'The DOCX opened read-only.' }
    $activeReport.Repaginate()
    foreach ($toc in $activeReport.TablesOfContents) { $toc.Update() }
    $activeReport.Repaginate()
    foreach ($toc in $activeReport.TablesOfContents) { $toc.UpdatePageNumbers() }
    $activeReport.Save()
    $activeReport.SaveAs2($legacy,0)
    $activeReport.Close(0)
    $activeReport = $null
    $details = foreach ($file in @($source,$legacy)) {
        $activeReport = $word.Documents.Open($file,$false,$true,$false)
        $activeReport.Repaginate()
        [pscustomobject]@{
            file=[System.IO.Path]::GetFileName($file)
            pages=$activeReport.ComputeStatistics(2)
            tables=$activeReport.Tables.Count
            inline_figures=$activeReport.InlineShapes.Count
            tables_of_contents=$activeReport.TablesOfContents.Count
        }
        $activeReport.Close(0)
        $activeReport = $null
    }
    if (($details[0].tables -ne $details[1].tables) -or
        ($details[0].inline_figures -ne $details[1].inline_figures) -or
        ($details[0].tables_of_contents -ne 1) -or ($details[1].tables_of_contents -ne 1)) {
        throw 'The re-opened Word documents do not preserve tables, figures or the contents field.'
    }
    $evidence=(Join-Path (Split-Path $source -Parent) '../outputs/metrics/word_verification.json')
    $details | ConvertTo-Json | Set-Content -LiteralPath $evidence -Encoding utf8
    $details | Format-Table -AutoSize
} finally {
    if ($activeReport) { $activeReport.Close(0) }
    if ($ownsInstance) { $word.Quit() }
}

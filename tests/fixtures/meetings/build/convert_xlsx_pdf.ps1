# 把素材里的 .xlsx 批量导出为 PDF（后端材料解析只认 pdf/docx/txt）。
# 依赖本机 Excel COM（xlPDF = 0）。用法：pwsh -File convert_xlsx_pdf.ps1
$ErrorActionPreference = 'Stop'
$root = Join-Path $PSScriptRoot '..'          # tests/fixtures/meetings
$out  = Join-Path $root '_upload'

$excel = New-Object -ComObject Excel.Application
$excel.Visible = $false
$excel.DisplayAlerts = $false
$excel.ScreenUpdating = $false

$ok = 0; $fail = @()
try {
  Get-ChildItem $root -Directory |
    Where-Object { $_.Name -notin @('build', '_upload') } |
    Sort-Object Name |
    ForEach-Object {
      $src = Join-Path $_.FullName 'materials'
      if (-not (Test-Path $src)) { return }
      $dst = Join-Path $out $_.Name
      New-Item -ItemType Directory -Force -Path $dst | Out-Null
      Get-ChildItem $src -Filter *.xlsx -File | Sort-Object Name | ForEach-Object {
        $pdf = Join-Path $dst ($_.BaseName + '.pdf')
        try {
          $wb = $excel.Workbooks.Open($_.FullName, $false, $true)   # ReadOnly
          foreach ($ws in $wb.Worksheets) {
            $ws.PageSetup.Orientation = 2          # 横向
            $ws.PageSetup.Zoom = $false
            $ws.PageSetup.FitToPagesWide = 1
            $ws.PageSetup.FitToPagesTall = $false
          }
          $wb.ExportAsFixedFormat(0, $pdf)
          $wb.Close($false)
          $size = (Get-Item $pdf).Length
          "{0,8:N0} B  {1}" -f $size, (Split-Path $pdf -Leaf)
          $ok++
        } catch {
          $fail += "$($_.Exception.Message) <- $($_.Name)"
        } finally {
          if ($wb) { try { $wb.Close($false) } catch {} ; $wb = $null }
        }
      }
    }
} finally {
  $excel.Quit()
  [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($excel)
}
"xlsx->pdf 成功 $ok 份"
if ($fail.Count) { "失败："; $fail | ForEach-Object { "  $_" } }

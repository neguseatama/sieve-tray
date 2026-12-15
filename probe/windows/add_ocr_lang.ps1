# The Windows probe language add: install one OCR language capability
# through the Features on Demand service and report the state change.
# Runs as
#   powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File add_ocr_lang.ps1 ^
#     -Capability Language.OCR~~~ja-JP~0.0.1.0

param([string]$Capability = 'Language.OCR~~~ja-JP~0.0.1.0')

$ErrorActionPreference = 'Stop'

try {
  # List every Japanese OCR capability the image carries, so the
  # report can tell a missing capability from a not installed one.
  Get-WindowsCapability -Online |
    Where-Object { $_.Name -like 'Language.OCR*ja-JP*' } |
    ForEach-Object { Write-Output ("FOUND " + $_.Name + " " + $_.State) }
  $capability = Get-WindowsCapability -Online -Name $Capability
  Write-Output ("STATE " + $capability.State)
  if ($capability.State -ne 'Installed') {
    $added = Add-WindowsCapability -Online -Name $Capability
    Write-Output ("ADD-RESTART " + $added.RestartNeeded)
    $capability = Get-WindowsCapability -Online -Name $Capability
    Write-Output ("STATE " + $capability.State)
  }
  exit 0
} catch {
  Write-Output ("ERR: " + $_.Exception.Message)
  exit 1
}

# The Windows probe: raster one PDF page to a PNG through the WinRT
# Windows.Data.Pdf API from Windows PowerShell 5.1.  Runs as
#   powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File pdf2png.ps1 ^
#     -PdfPath PDF -OutPng PNG -PageNumber N -Dpi 150
# and prints one OK line with the pixel dimensions on success, one
# ERR line with the exception message on failure.

param(
  [Parameter(Mandatory = $true)][string]$PdfPath,
  [Parameter(Mandatory = $true)][string]$OutPng,
  [int]$PageNumber = 1,
  [int]$Dpi = 150
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime]
$null = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapEncoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime]

$asTaskMethods = [System.WindowsRuntimeSystemExtensions].GetMethods()
$asTaskOperation = $asTaskMethods | Where-Object {
  $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
  $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
} | Select-Object -First 1
$asTaskAction = $asTaskMethods | Where-Object {
  $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
  $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction'
} | Select-Object -First 1

function Await-Operation($Operation, $ResultType) {
  $asTask = $asTaskOperation.MakeGenericMethod($ResultType)
  $task = $asTask.Invoke($null, @($Operation))
  $task.Wait() | Out-Null
  $task.Result
}

function Await-Action($Action) {
  $task = $asTaskAction.Invoke($null, @($Action))
  $task.Wait() | Out-Null
}

try {
  $folder = Await-Operation ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync((Split-Path -Parent $PdfPath))) ([Windows.Storage.StorageFolder])
  $file = Await-Operation ($folder.GetFileAsync((Split-Path -Leaf $PdfPath))) ([Windows.Storage.StorageFile])
  $pdf = Await-Operation ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
  if ($pdf.PageCount -lt $PageNumber) { throw "the PDF has no page $PageNumber" }
  $page = $pdf.GetPage($PageNumber - 1)
  $pageWidth = [math]::Round($page.Size.Width * $Dpi / 96.0)
  $pageHeight = [math]::Round($page.Size.Height * $Dpi / 96.0)
  $options = New-Object Windows.Data.Pdf.PdfPageRenderOptions
  $options.DestinationWidth = [UInt32]$pageWidth
  $stream = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
  Await-Action ($page.RenderToStreamAsync($stream, $options))
  $stream.Seek(0) | Out-Null
  $decoder = Await-Operation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
  $pixels = Await-Operation ($decoder.GetPixelDataAsync()) ([Windows.Graphics.Imaging.PixelDataProvider])
  $bytes = $pixels.DetachPixelData()
  $outFolder = Await-Operation ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync((Split-Path -Parent $OutPng))) ([Windows.Storage.StorageFolder])
  $outFile = Await-Operation ($outFolder.CreateFileAsync((Split-Path -Leaf $OutPng), [Windows.Storage.CreationCollisionOption]::ReplaceExisting)) ([Windows.Storage.StorageFile])
  $outStream = Await-Operation ($outFile.OpenAsync([Windows.Storage.FileAccessMode]::ReadWrite)) ([Windows.Storage.Streams.IRandomAccessStream])
  $encoder = Await-Operation ([Windows.Graphics.Imaging.BitmapEncoder]::CreateAsync([Windows.Graphics.Imaging.BitmapEncoder]::PngEncoderId, $outStream)) ([Windows.Graphics.Imaging.BitmapEncoder])
  $encoder.SetPixelData($decoder.BitmapPixelFormat, $decoder.BitmapAlphaMode, $decoder.PixelWidth, $decoder.PixelHeight, 96.0, 96.0, $bytes)
  Await-Action ($encoder.FlushAsync())
  Write-Output ("OK {0}x{1} page-size-dips={2:F1}x{3:F1}" -f $decoder.PixelWidth, $decoder.PixelHeight, $page.Size.Width, $page.Size.Height)
} catch {
  Write-Output ("ERR: " + $_.Exception.Message)
  exit 1
}

# The Windows probe OCR: read the text of a PNG through the WinRT
# Windows.Media.Ocr API from Windows PowerShell 5.1, or list the OCR
# languages the machine carries.  Runs as
#   powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File ocr.ps1 ^
#     -ImagePath PNG -LangTag en-US
#   powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File ocr.ps1 -Mode langs
# and prints the recognized text or one AVAILABLE line with the
# language tags and the maximum image dimension, one ERR line on
# failure.

param(
  [string]$ImagePath = '',
  [string]$LangTag = '',
  [ValidateSet('ocr', 'langs')][string]$Mode = 'ocr'
)

$ErrorActionPreference = 'Stop'
# The recognized Japanese text reaches the caller through the pipe; a
# cp1252 or cp437 pipe turns it into question marks, so the pipe
# carries UTF-8 on purpose.
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.Ocr.OcrEngine, Windows.Media.Ocr, ContentType = WindowsRuntime]
$null = [Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime]

$asTaskOperation = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
  $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
  $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
} | Select-Object -First 1

function Await-Operation($Operation, $ResultType) {
  $asTask = $asTaskOperation.MakeGenericMethod($ResultType)
  $task = $asTask.Invoke($null, @($Operation))
  $task.Wait() | Out-Null
  $task.Result
}

try {
  if ($Mode -eq 'langs') {
    $tags = [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages | ForEach-Object { $_.LanguageTag }
    Write-Output ("AVAILABLE " + ($tags -join ','))
    Write-Output ("MAXDIM " + [Windows.Media.Ocr.OcrEngine]::MaxImageDimension)
    exit 0
  }
  $folder = Await-Operation ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync((Split-Path -Parent $ImagePath))) ([Windows.Storage.StorageFolder])
  $file = Await-Operation ($folder.GetFileAsync((Split-Path -Leaf $ImagePath))) ([Windows.Storage.StorageFile])
  $stream = Await-Operation ($file.OpenReadAsync()) ([Windows.Storage.Streams.IRandomAccessStreamWithContentType, Windows.Storage.Streams, ContentType = WindowsRuntime])
  $decoder = Await-Operation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
  $bitmap = Await-Operation ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
  $engine = $null
  if ($LangTag) {
    $lang = New-Object Windows.Globalization.Language -ArgumentList $LangTag
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang)
  } else {
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
  }
  if ($null -eq $engine) {
    Write-Output ("ERR: no OCR engine for '" + $LangTag + "'")
    exit 3
  }
  $result = Await-Operation ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
  Write-Output $result.Text
} catch {
  Write-Output ("ERR: " + $_.Exception.Message)
  exit 1
}

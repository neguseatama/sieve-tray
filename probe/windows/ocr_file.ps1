# The Windows file-handoff OCR measurement: recognize the text of one
# image through the WinRT Windows.Media.Ocr API from Windows PowerShell
# 5.1 and write the recognized text and the run status into files the
# caller reads, never through the standard output.  Runs as
#   powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File ocr_file.ps1 ^
#     -ImagePath PNG -LangTag en-US -OutFile TXT -StatusFile JSON
#   powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File ocr_file.ps1 ^
#     -Mode langs -StatusFile JSON
# The status file carries one JSON object: {"ok":true,"languages":[...]}
# for the langs mode, {"ok":true} after a written text file, and
# {"ok":false,"error":"<word>"} on the closed failure words
# (language_missing / image_too_large / failed).  The text file carries
# the recognized text as UTF-8 without a BOM and with LF newlines; the
# standard output stays silent.

param(
  [string]$ImagePath = '',
  [string]$LangTag = '',
  [string]$OutFile = '',
  [string]$StatusFile = '',
  [ValidateSet('ocr', 'langs')][string]$Mode = 'ocr'
)

$ErrorActionPreference = 'Stop'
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

function Write-Status($Json) {
  # ASCII only, UTF-8 without a BOM, one trailing LF.
  [IO.File]::WriteAllText($StatusFile, $Json + "`n",
    (New-Object System.Text.UTF8Encoding($false)))
}

function Write-TextUtf8($Text) {
  # The recognized text as UTF-8 without a BOM, LF newlines.
  $text = $Text -replace "`r`n", "`n"
  [IO.File]::WriteAllText($OutFile, $text + "`n",
    (New-Object System.Text.UTF8Encoding($false)))
}

function Write-Failure($Word) {
  Write-Status ('{"ok":false,"error":"' + $Word + '"}')
  exit 2
}

try {
  if ($Mode -eq 'langs') {
    $tags = @([Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages | ForEach-Object { $_.LanguageTag })
    $list = ($tags | ForEach-Object { '"' + $_ + '"' }) -join ','
    Write-Status ('{"ok":true,"languages":[' + $list + ']}')
    exit 0
  }
  $stream = Await-Operation ([Windows.Storage.StorageFile]::GetFileFromPathAsync($ImagePath)) ([Windows.Storage.StorageFile]) | ForEach-Object { Await-Operation ($_.OpenReadAsync()) ([Windows.Storage.Streams.IRandomAccessStreamWithContentType, Windows.Storage.Streams, ContentType = WindowsRuntime]) }
  $decoder = Await-Operation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
  if ($decoder.PixelWidth -gt [Windows.Media.Ocr.OcrEngine]::MaxImageDimension -or
      $decoder.PixelHeight -gt [Windows.Media.Ocr.OcrEngine]::MaxImageDimension) {
    Write-Failure 'image_too_large'
  }
  $bitmap = Await-Operation ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
  $engine = $null
  if ($LangTag) {
    $lang = New-Object Windows.Globalization.Language -ArgumentList $LangTag
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang)
  } else {
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
  }
  if ($null -eq $engine) {
    Write-Failure 'language_missing'
  }
  $result = Await-Operation ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
  Write-TextUtf8 $result.Text
  Write-Status '{"ok":true}'
  exit 0
} catch {
  Write-Failure 'failed'
}

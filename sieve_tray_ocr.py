"""
sieve_tray_ocr.py - the pure model layer of the Page Images & OCR
page: the OS route decisions, the output naming, the dimension and
language pickers, the OS scripts (macOS JXA + PDFKit + Vision,
Windows PowerShell 5.1 + WinRT) and the per-page runner.

The page makes two things available with the OS's own features only:
a PDF page becomes a PNG, and a PDF page or a PNG/JPEG image becomes
text through the OS standard text recognition (macOS Vision,
Windows Windows.Media.Ocr).  Linux has no standard route - the page
says so and stays disabled.  The recognition results are observations:
they can differ with the OS version and the language packs, so the
page promises no accuracy and the results never enter the processing
records.  The originals are only ever read; the outputs are new files
in the folder the page picks; the run writes all of the outputs or
none of them: an output name that already exists stops the run before
anything is written.

The layer imports no Qt, so the runs are testable without a
QApplication.  Every OS script writes its result into files the
runner reads - never onto the standard output (the console encodings
differ per machine).  The macOS OCR rides one compiled Vision
helper: the JXA Vision recognition garbles the Japanese strings on
every measured handoff (the standard output and the pure NSString
file route both), while the compiled helper answers the same strings
in English and Japanese.  The helper's source rides the module as a
string and is compiled once with swiftc into the settings home, the
binary name keyed by the source's sha256; without a compiler the JXA
script stays the English-only OCR and the other languages say the
closed word runtime_missing.
The refusal words form one closed vocabulary (os_unsupported /
runtime_missing / language_missing / image_too_large / encrypted /
unreadable / exists / failed); the i18n layer carries the display
sentences for exactly these words, and a word outside the vocabulary
keeps its raw form.  The page-range words ride the pdf module's own
vocabulary (the same parser and the same display sentences).
"""

import hashlib
import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from pypdf import PdfReader

import sieve_tray_pdf

# the page's own file lane: the drop registration references this
# constant, never a copy (the PDFs raster and the images OCR)
OCR_FILE_EXTS = frozenset({".pdf", ".png", ".jpg", ".jpeg"})

# the image inputs the OCR operation reads (the PDFs ride the ranges)
IMAGE_INPUT_EXTS = frozenset({".png", ".jpg", ".jpeg"})

# the closed dpi set and the default (both operations raster at 150)
DPI_CHOICES = (75, 150, 200, 300)
DEFAULT_DPI = 150

# one OS call's budget: a call that answers within it finishes, a
# longer one dies with its whole process tree and the run says failed
CALL_TIMEOUT_S = 120

# the Windows OCR engine's own image limit, measured on the release
# runner (Windows.Media.Ocr.OcrEngine.MaxImageDimension)
WINDOWS_MAX_IMAGE_DIMENSION = 10000

# the closed refusal words, in their display order
RESULT_WORDS = ("os_unsupported", "runtime_missing", "language_missing",
                "image_too_large", "encrypted", "unreadable", "exists",
                "failed")

# the route words the status line carries: the macOS compiled Vision
# helper and its JXA fallback, and the Windows WinRT path (the page's
# own measured routes)
ROUTE_WORDS = ("vision-swift", "vision-jxa", "winrt")

_POWERSHELL_ARGS = ("powershell", "-NoProfile", "-NonInteractive",
                    "-ExecutionPolicy", "Bypass", "-File")


def result_words():
    """The closed refusal words, in their fixed order."""
    return RESULT_WORDS


def word_display_key(word):
    """The i18n key of one refusal word, or ``None`` outside the
    vocabulary (the caller then keeps the raw word)."""
    if word in RESULT_WORDS:
        return "ocr_word_" + word
    return None


def route_display_key(route):
    """The i18n key of one route word, or ``None`` outside the set."""
    if route in ROUTE_WORDS:
        return "ocr_route_" + route.replace("-", "_")
    return None


def ocr_support(system):
    """The route word one OS carries, or ``os_unsupported``.  ``system``
    is the ``platform.system()`` string.  macOS's word is the primary
    OCR route; the JXA route stays the fallback that runs when the
    Swift compiler is missing, and it answers English only."""
    if system == "Darwin":
        return "vision-swift"
    if system == "Windows":
        return "winrt"
    return "os_unsupported"


def current_system():
    """The running OS's ``platform.system()`` string, in one place so
    the page and the tests ask the same source."""
    return platform.system()


def system_version(system):
    """The one-line OS version the status line carries."""
    if system == "Darwin":
        return "macOS " + platform.mac_ver()[0]
    if system == "Windows":
        release, build = platform.win32_ver()[0], platform.win32_ver()[1]
        return "Windows " + release + " (" + build + ")"
    return system


# ---------------------------------------------------------------------------
# the output names: decided by the operation, never by the clock
# ---------------------------------------------------------------------------

def page_png_name(stem, page):
    """``a`` page 3 writes ``a_p003.png``; the number grows past three
    digits naturally."""
    return f"{stem}_p{page:03d}.png"


def page_txt_name(stem, page):
    """``a`` page 3 writes ``a_p003.txt`` - the OCR output of one PDF
    page."""
    return f"{stem}_p{page:03d}.txt"


def image_txt_name(stem):
    """The OCR output of one image file: ``a`` writes ``a.txt``."""
    return stem + ".txt"


def raster_dimensions(dpi, width_pt, height_pt):
    """The pixel dimensions one page raster carries: the points scaled
    from the PDF's 72 dpi to the chosen dpi and rounded."""
    return (round(width_pt * dpi / 72), round(height_pt * dpi / 72))


# ---------------------------------------------------------------------------
# the language pick: the requested tag against the tags the OS itself
# listed.  The case and the region differences (ja / ja-JP) absorb.
# ---------------------------------------------------------------------------

LANGUAGE_MISSING = "language_missing"


def pick_language(requested, available):
    """The available tag that answers the requested language, or
    ``language_missing``.  An exact tag match wins (case-insensitive);
    the primary subtag (the part before the first ``-``) answers next,
    in the OS's own order."""
    if not isinstance(requested, str) or not available:
        return LANGUAGE_MISSING
    req = requested.strip().lower()
    if not req:
        return LANGUAGE_MISSING
    for tag in available:
        if isinstance(tag, str) and tag.strip().lower() == req:
            return tag
    primary = req.split("-")[0]
    for tag in available:
        if isinstance(tag, str) \
                and tag.strip().lower().split("-")[0] == primary:
            return tag
    return LANGUAGE_MISSING


# ---------------------------------------------------------------------------
# the result file reading: the scripts write UTF-8 (no BOM) with LF
# newlines and one trailing LF; the tail normalization keeps the char
# count stable whatever the tail carried.  Pure.
# ---------------------------------------------------------------------------

def text_chars(text):
    """The char count of one recognized text: the trailing newline
    runs normalize to exactly one LF, empty stays empty."""
    if not isinstance(text, str):
        return 0
    body = text.rstrip("\r\n")
    if not body:
        return 0
    return len(body) + 1


def _read_result(path):
    """The UTF-8 text of one result file, a BOM tolerated."""
    return Path(path).read_text(encoding="utf-8-sig")


def _read_status(path):
    """The script's status object, or ``None`` when the file is
    missing or not JSON (the run then says failed)."""
    try:
        parsed = json.loads(_read_result(path))
    except (OSError, ValueError):
        return None
    return parsed if isinstance(parsed, dict) else None


# ---------------------------------------------------------------------------
# the input check: the reader refuses the encrypted and the broken
# PDFs with the closed words (the same vocabulary the pdf module
# carries) and answers the page count and the pages' point sizes.
# ---------------------------------------------------------------------------

def _open_pdf(path):
    """The reader of one input file, or ``ValueError`` carrying the
    closed input word: ``encrypted`` for an encrypted file,
    ``unreadable`` for anything the parser cannot open."""
    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            raise ValueError("encrypted")
        len(reader.pages)
        return reader
    except ValueError:
        raise
    except Exception:  # noqa: BLE001 - any parser failure is unreadable
        raise ValueError("unreadable")


# ---------------------------------------------------------------------------
# the OS scripts: the sources ride the module as strings and land in
# the run's fresh temporary folder, so the wheel and the frozen build
# carry them without data files.  Every script writes a status JSON
# (ASCII, UTF-8, LF) and - for the OCR - the recognized text as UTF-8
# (no BOM) with LF newlines; the standard output stays silent.
# ---------------------------------------------------------------------------

_JXA_SCRIPT = r"""
// The macOS page raster and OCR: one PDF page becomes a PNG through
// PDFKit, one image's text comes back through Vision, and the Vision
// language list comes back for the picker.  Runs as
//   osascript -l JavaScript <script> raster PDF PAGE PNG DPI STATUS
//   osascript -l JavaScript <script> ocr PNG LANGS TEXT STATUS
//   osascript -l JavaScript <script> langs STATUS
// PAGE is the one based page number.  The status file carries one
// JSON object; the recognized text lands in its own UTF-8 file with
// the strings staying NSString end to end - no JS string is ever
// built from them (the measured garbling sat in the string handoff,
// so the file route and the pure ObjC join are the fix the product
// rides).

ObjC.import('Cocoa');
ObjC.import('ImageIO');
// PDFKit rides the Quartz framework: without this import $.PDFDocument
// is undefined and every raster dies before the first page (the probe
// rounds measured the import on the release runners; Cocoa alone does
// not carry PDFKit).
ObjC.import('Quartz');
ObjC.import('Vision');

var NSUTF8 = 4;
var BOX_MEDIA = 0;          // PDFDisplayBox mediaBox
var FILE_TYPE_PNG = 4;      // NSBitmapImageFileType png

function fail(message) {
  throw new Error(message);
}

function isNilRef(value) {
  if (value === undefined || value === null) return true;
  try {
    if (typeof value.isNil === 'function' && value.isNil()) return true;
  } catch (err) {}
  try {
    var unwrapped = ObjC.unwrap(value);
    if (unwrapped === undefined || unwrapped === null) return true;
  } catch (err) {}
  return false;
}

function writeUtf8(jsText, path) {
  var error = Ref();
  var ok = $.NSString.stringWithString(jsText)
      .writeToFileAtomicallyEncodingError(path, true, NSUTF8, error);
  if (!ok) fail('write failed for ' + path);
}

function writeStatus(object, path) {
  writeUtf8(JSON.stringify(object) + '\n', path);
}

// The recognized text file: the candidate strings stay NSString end
// to end and one trailing LF rides the join.
function writeTextFile(request, path) {
  var observations = request.results;
  var lines = $.NSMutableArray.alloc.initWithCapacity(observations.count);
  for (var i = 0; i < observations.count; i++) {
    var candidates = observations.objectAtIndex(i).topCandidates(1);
    if (candidates.count > 0) {
      lines.addObject(candidates.objectAtIndex(0).string);
    }
  }
  var joined = lines.componentsJoinedByString('\n').stringByAppendingString('\n');
  var error = Ref();
  var ok = joined.writeToFileAtomicallyEncodingError(path, true, NSUTF8, error);
  if (!ok) fail('write failed for ' + path);
}

function rasterPage(pdfPath, pageNumber, outPath, dpi, statusPath) {
  var doc = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(pdfPath));
  if (isNilRef(doc)) fail('PDFDocument init failed for ' + pdfPath);
  if (pageNumber > doc.pageCount) fail('page out of range');
  // PDFKit pages are zero based and PAGE is the one based number.
  var page = doc.pageAtIndex(pageNumber - 1);
  var bounds = page.boundsForBox(BOX_MEDIA);
  var scale = dpi / 72.0;
  var size = $.NSMakeSize(bounds.size.width * scale,
                          bounds.size.height * scale);
  var image = page.thumbnailOfSizeForBox(size, BOX_MEDIA);
  if (isNilRef(image)) fail('no page image');
  var rep = null;
  try {
    rep = $.NSBitmapImageRep.imageRepWithData(image.TIFFRepresentation);
  } catch (e) {}
  if (isNilRef(rep)) {
    rep = $.NSBitmapImageRep.imageRepWithData(
        image.image.TIFFRepresentation);
  }
  if (isNilRef(rep)) fail('no bitmap rep');
  var png = rep.representationUsingTypeProperties(FILE_TYPE_PNG,
                                                  $.NSDictionary.dictionary);
  if (!png.writeToFileAtomically(outPath, true)) {
    fail('PNG write failed for ' + outPath);
  }
  writeStatus({ok: true, width: Number(rep.pixelsWide),
               height: Number(rep.pixelsHigh)}, statusPath);
}

function setRecognitionLanguages(request, langs) {
  var list = $.NSMutableArray.alloc.initWithCapacity(langs.length);
  for (var i = 0; i < langs.length; i++) {
    list.addObject(ObjC.wrap(langs[i]));
  }
  request.recognitionLanguages = list;
  var readback = ObjC.deepUnwrap(request.recognitionLanguages);
  var same = Array.isArray(readback) && readback.length === langs.length;
  for (var i = 0; same && i < langs.length; i++) {
    if (readback[i] !== langs[i]) same = false;
  }
  if (!same) fail('recognitionLanguages did not apply');
}

function ocrImage(pngPath, langs, textPath, statusPath) {
  var source = $.CGImageSourceCreateWithURL(
      $.NSURL.fileURLWithPath(pngPath), $());
  if (isNilRef(source)) fail('CGImageSource init failed');
  var cg = $.CGImageSourceCreateImageAtIndex(source, 0, $());
  if (isNilRef(cg)) fail('no CGImage from the image');
  var handler = $.VNImageRequestHandler.alloc.initWithCGImageOptions(
      cg, $.NSDictionary.dictionary);
  var request = $.VNRecognizeTextRequest.alloc.init;
  request.recognitionLevel = 1;  // VNRequestTextRecognitionLevelAccurate
  request.usesLanguageCorrection = false;
  setRecognitionLanguages(request, langs);
  var error = Ref();
  var done = handler.performRequestsError(
      $.NSArray.arrayWithObject(request), error);
  if (!done) fail('the recognition request failed');
  writeTextFile(request, textPath);
  writeStatus({ok: true}, statusPath);
}

function supportedLanguages(statusPath) {
  var request = $.VNRecognizeTextRequest.alloc.init;
  var error = Ref();
  var langs = request.supportedRecognitionLanguagesAndReturnError(error);
  if (isNilRef(langs)) fail('no supported language list');
  writeStatus({ok: true, languages: ObjC.deepUnwrap(langs)}, statusPath);
}

function run(argv) {
  var mode = argv[0];
  if (mode === 'raster') {
    rasterPage(argv[1], parseInt(argv[2], 10), argv[3],
               parseInt(argv[4], 10), argv[5]);
    return '';
  }
  if (mode === 'ocr') {
    ocrImage(argv[1], argv[2].split(','), argv[3], argv[4]);
    return '';
  }
  if (mode === 'langs') {
    supportedLanguages(argv[1]);
    return '';
  }
  fail('unknown mode ' + mode);
  return '';
}
"""

_PS_PDF2PNG_SCRIPT = r"""
# The Windows page raster: one PDF page becomes a PNG through the
# WinRT Windows.Data.Pdf API from Windows PowerShell 5.1 (pwsh 7
# cannot resolve the WinRT types).  Runs as
#   powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File <script> ^
#     -PdfPath PDF -OutPng PNG -PageNumber N -Dpi D -StatusFile JSON
# The status file carries {"ok":true,"width":W,"height":H} or
# {"ok":false,"error":"failed"}; the standard output stays silent.

param(
  [Parameter(Mandatory = $true)][string]$PdfPath,
  [Parameter(Mandatory = $true)][string]$OutPng,
  [int]$PageNumber = 1,
  [int]$Dpi = 150,
  [Parameter(Mandatory = $true)][string]$StatusFile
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

function Write-Status($Json) {
  [IO.File]::WriteAllText($StatusFile, $Json + "`n",
    (New-Object System.Text.UTF8Encoding($false)))
}

function Write-Failure($Word) {
  Write-Status ('{"ok":false,"error":"' + $Word + '"}')
  exit 1
}

try {
  $folder = Await-Operation ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync((Split-Path -Parent $PdfPath))) ([Windows.Storage.StorageFolder])
  $file = Await-Operation ($folder.GetFileAsync((Split-Path -Leaf $PdfPath))) ([Windows.Storage.StorageFile])
  $pdf = Await-Operation ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
  if ($pdf.PageCount -lt $PageNumber) { throw "the PDF has no page $PageNumber" }
  $page = $pdf.GetPage($PageNumber - 1)
  # the page size is in DIPs (96 per inch); the destination width in
  # pixels is the points scaled to the chosen dpi and rounded
  $pageWidth = [Math]::Round($page.Size.Width * $Dpi / 96.0)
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
  Write-Status ('{"ok":true,"width":' + $decoder.PixelWidth + ',"height":' + $decoder.PixelHeight + '}')
} catch {
  Write-Failure 'failed'
}
"""

_PS_OCR_SCRIPT = r"""
# The Windows OCR: one image's text comes back through the WinRT
# Windows.Media.Ocr API from Windows PowerShell 5.1, and the OCR
# language list the machine carries comes back for the picker.  Runs as
#   powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File <script> ^
#     -ImagePath PNG -LangTag en-US -OutFile TXT -StatusFile JSON
#   powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File <script> ^
#     -Mode langs -StatusFile JSON
# The status file carries {"ok":true}, the language list object, or
# {"ok":false,"error":"<word>"} on the closed failure words
# (image_too_large / language_missing / failed).  The recognized text
# lands in its own UTF-8 (no BOM) file with LF newlines; the standard
# output stays silent.

param(
  [string]$ImagePath = '',
  [string]$LangTag = '',
  [string]$OutFile = '',
  [Parameter(Mandatory = $true)][string]$StatusFile,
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
  [IO.File]::WriteAllText($StatusFile, $Json + "`n",
    (New-Object System.Text.UTF8Encoding($false)))
}

function Write-TextUtf8($Text) {
  $text = $Text -replace "`r`n", "`n"
  [IO.File]::WriteAllText($OutFile, $text + "`n",
    (New-Object System.Text.UTF8Encoding($false)))
}

function Write-Failure($Word) {
  Write-Status ('{"ok":false,"error":"' + $Word + '"}')
  exit 1
}

try {
  if ($Mode -eq 'langs') {
    $tags = @([Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages | ForEach-Object { $_.LanguageTag })
    $list = ($tags | ForEach-Object { '"' + $_ + '"' }) -join ','
    $maxdim = [Windows.Media.Ocr.OcrEngine]::MaxImageDimension
    Write-Status ('{"ok":true,"languages":[' + $list + '],"max_dimension":' + $maxdim + '}')
    exit 0
  }
  $folder = Await-Operation ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync((Split-Path -Parent $ImagePath))) ([Windows.Storage.StorageFolder])
  $file = Await-Operation ($folder.GetFileAsync((Split-Path -Leaf $ImagePath))) ([Windows.Storage.StorageFile])
  $stream = Await-Operation ($file.OpenReadAsync()) ([Windows.Storage.Streams.IRandomAccessStreamWithContentType, Windows.Storage.Streams, ContentType = WindowsRuntime])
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
} catch {
  Write-Failure 'failed'
}
"""

# the script file names per system, in the write order
SCRIPT_FILES = {
    "Darwin": ("sieve_tray_ocr_mac.jxa.js",),
    "Windows": ("sieve_tray_ocr_win_pdf2png.ps1",
                "sieve_tray_ocr_win_ocr.ps1"),
}

SCRIPT_SOURCES = {
    "sieve_tray_ocr_mac.jxa.js": _JXA_SCRIPT,
    "sieve_tray_ocr_win_pdf2png.ps1": _PS_PDF2PNG_SCRIPT,
    "sieve_tray_ocr_win_ocr.ps1": _PS_OCR_SCRIPT,
}


def _write_scripts(folder, system):
    """The run's own copies of one system's scripts, in the fresh
    temp folder."""
    paths = {}
    for name in SCRIPT_FILES[system]:
        path = Path(folder) / name
        path.write_text(SCRIPT_SOURCES[name], encoding="utf-8",
                        newline="\n")
        paths[name] = str(path)
    return paths


# ---------------------------------------------------------------------------
# the macOS Swift route: the OCR image step rides one compiled Vision
# helper.  The JXA Vision recognition garbles the Japanese strings on
# every measured handoff - the standard output and the pure NSString
# file route both - while the compiled helper answers the same strings
# in English and Japanese.  The helper's source rides the module as a
# string; the run writes it into the cache folder and compiles it once
# with swiftc, the binary name keyed by the source's sha256, so an
# unchanged source never compiles again.  The compile walks every
# swiftc seat that is a file, in the tried order, until one seat
# produces the binary (the macos-15 main run measured the toolchain
# seat answering without the binary on the runner the shim carries),
# and the compiler call carries the probed developer directory in
# DEVELOPER_DIR when the parent names none.  The cache folder sits in
# the settings home the storage module roots at.  Without a compiler
# the run falls back to the JXA script's OCR, which answers English
# only; the other languages say the closed word runtime_missing.  The
# page raster and the language list stay on the JXA script in both
# shapes.
# ---------------------------------------------------------------------------

SWIFT_SOURCE_NAME = "sieve_tray_ocr_mac.swift"

SWIFT_OCR_SOURCE = r"""
// The macOS OCR as one compiled helper: one image's text comes back
// through Vision and lands in files.  Runs as
//   <binary> IMAGE LANGS TEXT STATUS
// LANGS is a comma separated BCP-47 list, for example en-US or
// ja-JP.  The recognized text lands in its own UTF-8 (no BOM) file
// with LF newlines and one trailing LF, the strings straight from the
// recognition candidates; the status file carries one JSON object
// ({"ok":true} or {"ok":false,"error":"failed"}).  The standard
// output stays silent.

import AppKit
import Foundation
import Vision

func writeStatus(_ body: String, _ path: String) {
    guard let payload = (body + "\n").data(using: .utf8) else {
        return
    }
    try? payload.write(to: URL(fileURLWithPath: path), options: .atomic)
}

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(
        ("error: " + message + "\n").data(using: .utf8)!)
    let args = CommandLine.arguments
    if args.count > 4 {
        writeStatus("{\"ok\":false,\"error\":\"failed\"}", args[4])
    }
    exit(1)
}

let args = CommandLine.arguments
guard args.count == 5 else {
    // no status path to answer into - the runner reads the missing
    // status file as failed
    FileHandle.standardError.write(
        "error: expected IMAGE LANGS TEXT STATUS\n".data(using: .utf8)!)
    exit(2)
}
let imagePath = args[1]
let langs = args[2].split(separator: ",").map(String.init)
let textPath = args[3]
let statusPath = args[4]

guard let image = NSImage(contentsOfFile: imagePath) else {
    fail("no image for \(imagePath)")
}
guard let cg = image.cgImage(forProposedRect: nil, context: nil,
                             hints: nil) else {
    fail("no CGImage from the image")
}
let handler = VNImageRequestHandler(cgImage: cg, options: [:])
let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.usesLanguageCorrection = false
request.recognitionLanguages = langs
do {
    try handler.perform([request])
} catch {
    fail("the recognition request failed: \(error.localizedDescription)")
}
var lines: [String] = []
for observation in request.results ?? [] {
    if let top = observation.topCandidates(1).first {
        lines.append(top.string)
    }
}
let joined = lines.joined(separator: "\n") + "\n"
guard let data = joined.data(using: .utf8) else {
    fail("no UTF-8 data for the recognized text")
}
do {
    try data.write(to: URL(fileURLWithPath: textPath), options: .atomic)
} catch {
    fail("text write failed: \(error.localizedDescription)")
}
writeStatus("{\"ok\":true}", statusPath)
"""

def swift_binary_stem(source_text):
    """The compiled helper's binary name stem: the source's sha256 in
    full, so a changed source gets its own binary and an unchanged
    source reuses the compiled one."""
    return "sieve-ocr-" + hashlib.sha256(
        source_text.encode("utf-8")).hexdigest()


def xcode_select_argv():
    """The compiler probe's argv: the developer directory path."""
    return ["xcode-select", "-p"]


def swiftc_compiler_path(devdir):
    """The swiftc inside one developer directory, or ``None``."""
    if not devdir:
        return None
    return str(Path(devdir) / "usr" / "bin" / "swiftc")


def swiftc_compiler_candidates(devdir):
    """The swiftc seats one developer directory offers, in the tried
    order: the developer directory's own bin (the Xcode shim, and the
    whole answer of a Command Line Tools install), the Xcode
    toolchain's real binary, and the system shim at ``/usr/bin``,
    whose dispatch rides ``xcode-select``'s answer and the toolchain
    names the compile env carries.  The macos-15 release runner ships
    its Xcode without the ``usr/bin`` seat, so there the toolchain
    seat or the shim carries the compile.  No developer directory,
    no seat."""
    if not devdir:
        return []
    root = Path(devdir)
    return [swiftc_compiler_path(devdir),
            str(root / "Toolchains" / "XcodeDefault.xctoolchain"
                / "usr" / "bin" / "swiftc"),
            "/usr/bin/swiftc"]


def resolve_swift_compiler(candidates):
    """The first seat that is a file, or ``None``.  A seat that sits
    there but does not run hands the compile to the next real seat
    (the compile walks every real seat, the 2.31.0 shape below) - the
    resolve only owes the diagnosis the seat the compile tries first."""
    for seat in candidates:
        if seat and Path(seat).is_file():
            return str(seat)
    return None


def real_swift_seats(candidates):
    """The seats that are really there, in the list's own order - the
    compile walks exactly these.  A directory in the seat list is no
    compiler either."""
    return [str(seat) for seat in candidates
            if seat and Path(seat).is_file()]


def swiftc_argv(compiler, source_path, binary_path):
    """The compile's argv, in the measured plain form."""
    return [str(compiler), str(source_path), "-o", str(binary_path)]


def swift_ocr_argv(binary_path, image_path, lang_tag, text_path,
                   status_path):
    """One image OCR's argv on the compiled helper."""
    return [str(binary_path), str(image_path), str(lang_tag),
            str(text_path), str(status_path)]


def default_cache_dir():
    """The compiled helper's cache folder: the settings home the
    storage module roots at, under its own folder."""
    return Path.home() / ".sieve_tray" / "ocr"


def probe_swift_compiler(env_base=None, timeout_s=None):
    """The developer directory from ``xcode-select -p``, or ``None``:
    the probe answers ``None`` when the command is missing, fails,
    answers nothing, or dies on the budget."""
    timeout_s = CALL_TIMEOUT_S if timeout_s is None else timeout_s
    env_base = os.environ if env_base is None else env_base
    env = build_env(env_base, False, tempfile.gettempdir())
    try:
        proc = subprocess.Popen(
            xcode_select_argv(), env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            start_new_session=True)
    except OSError:
        return None
    try:
        out, _err = proc.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        _kill_tree(proc, False)
        proc.wait()
        return None
    except BaseException:
        _kill_tree(proc, False)
        raise
    if proc.returncode != 0:
        return None
    devdir = out.decode("utf-8", "replace").strip()
    return devdir or None


# ---------------------------------------------------------------------------
# the call plans: the argv lists one script invocation carries.  Pure.
# ---------------------------------------------------------------------------

def raster_argv(system, script_path, src, png_path, page, dpi,
                status_path):
    """One page raster's argv.  macOS rides osascript, Windows rides
    the measured PowerShell 5.1 flags."""
    if system == "Darwin":
        return ["osascript", "-l", "JavaScript", script_path,
                "raster", str(src), str(page), str(png_path), str(dpi),
                str(status_path)]
    if system == "Windows":
        return list(_POWERSHELL_ARGS) + [script_path,
                                         "-PdfPath", str(src),
                                         "-OutPng", str(png_path),
                                         "-PageNumber", str(page),
                                         "-Dpi", str(dpi),
                                         "-StatusFile", str(status_path)]
    raise ValueError(system)


def ocr_argv(system, script_path, image_path, lang_tag, text_path,
             status_path):
    """One image OCR's argv."""
    if system == "Darwin":
        return ["osascript", "-l", "JavaScript", script_path,
                "ocr", str(image_path), str(lang_tag), str(text_path),
                str(status_path)]
    if system == "Windows":
        return list(_POWERSHELL_ARGS) + [script_path,
                                         "-ImagePath", str(image_path),
                                         "-LangTag", str(lang_tag),
                                         "-OutFile", str(text_path),
                                         "-StatusFile", str(status_path)]
    raise ValueError(system)


def langs_argv(system, script_path, status_path):
    """The language list's argv."""
    if system == "Darwin":
        return ["osascript", "-l", "JavaScript", script_path,
                "langs", str(status_path)]
    if system == "Windows":
        return list(_POWERSHELL_ARGS) + [script_path,
                                         "-Mode", "langs",
                                         "-StatusFile", str(status_path)]
    raise ValueError(system)


# ---------------------------------------------------------------------------
# the environment: the allowlist.  Nothing else passes - the parent's
# tokens, keys and tool settings stay with the parent (the same
# measured allowlist the Scratch Run page rides; osascript and
# powershell need no more).
# ---------------------------------------------------------------------------

def build_env(base_env, windows, tmp_dir):
    """The child's environment: the allowlisted variables only.
    POSIX carries PATH and LANG (the parent's, when set); Windows
    carries PATH, SystemRoot, PATHEXT and COMSPEC (the parent's) and
    TEMP and TMP pointed at the run folder."""
    if windows:
        lowered = {key.lower(): value for key, value in base_env.items()}
        env = {}
        for name in ("PATH", "SystemRoot", "PATHEXT", "COMSPEC"):
            value = lowered.get(name.lower())
            if value is not None:
                env[name] = value
        for name in ("TEMP", "TMP"):
            env[name] = tmp_dir
        return env
    env = {}
    for name in ("PATH", "LANG"):
        value = base_env.get(name)
        if value is not None:
            env[name] = value
    return env


# the compile's own environment names: the toolchain reads its SDK and
# toolchain seats from these (SDKROOT, DEVELOPER_DIR, TOOLCHAINS), the
# target floor from MACOSX_DEPLOYMENT_TARGET and the module cache
# seats from HOME, TMPDIR and TEMP - the script allowlist above misses
# them, and the measured macos-15 runner compile fell back on exactly
# that miss (the probe proved the compiler works with the parent's own
# environment present)
_COMPILE_ENV_NAMES = ("HOME", "TMPDIR", "TEMP", "SDKROOT",
                      "DEVELOPER_DIR", "TOOLCHAINS",
                      "MACOSX_DEPLOYMENT_TARGET")


def build_compile_env(base_env, tmp_dir, devdir=None):
    """The compiler call's environment: the script allowlist (PATH,
    LANG) plus the toolchain's own names above, the parent's, when set
    - nothing else passes, so the parent's tokens and keys stay with
    the parent.  A probed developer directory answers DEVELOPER_DIR
    when the parent carries none, so the toolchain seat and the shim
    both resolve their SDK from the directory the probe measured (the
    runner's own environment names none of them).  The compile rides
    this; the scripts keep the plain allowlist."""
    env = build_env(base_env, False, tmp_dir)
    for name in _COMPILE_ENV_NAMES:
        value = base_env.get(name)
        if value is not None:
            env[name] = value
    if devdir and "DEVELOPER_DIR" not in env:
        env["DEVELOPER_DIR"] = str(devdir)
    return env


def _resolve_system(system):
    return system if system is not None else platform.system()


# ---------------------------------------------------------------------------
# the language list: one call, the tags the OS itself carries.
# ---------------------------------------------------------------------------

def list_languages(system=None, env_base=None, timeout_s=None,
                   folder=None):
    """The tags one OS's recognizer carries:
    ``{"ok": True, "languages": [...], "route": word,
    "max_dimension": int|None}`` or ``{"ok": False, "error": word,
    "route": word}``.  ``folder`` is the caller-provided workspace
    (a fresh temp folder when ``None``); the call blocks and the
    caller owes it one worker thread, like every other run."""
    system = _resolve_system(system)
    route = ocr_support(system)
    if route == "os_unsupported":
        return {"ok": False, "error": "os_unsupported", "route": None}
    timeout_s = CALL_TIMEOUT_S if timeout_s is None else timeout_s
    env_base = os.environ if env_base is None else env_base
    own_folder = folder is None
    tmp_dir = tempfile.mkdtemp(prefix="sieve-ocr-langs-") if own_folder \
        else folder
    try:
        return _list_languages_in(system, route, tmp_dir, env_base,
                                  timeout_s)
    finally:
        if own_folder:
            shutil.rmtree(tmp_dir, ignore_errors=True)


def _list_languages_in(system, route, tmp_dir, env_base, timeout_s):
    scripts = _write_scripts(tmp_dir, system)
    script = scripts[SCRIPT_FILES[system][-1]]
    status_path = str(Path(tmp_dir) / "langs-status.json")
    argv = langs_argv(system, script, status_path)
    result = _run_call(argv, build_env(env_base, system == "Windows",
                                       tmp_dir), timeout_s)
    status = _read_status(status_path)
    if result != "ok" or status is None or not status.get("ok"):
        word = "failed"
        if isinstance(status, dict) and not status.get("ok"):
            word = status.get("error") or "failed"
        return {"ok": False, "error": word, "route": route}
    tags = status.get("languages")
    if not isinstance(tags, list):
        return {"ok": False, "error": "failed", "route": route}
    maxdim = status.get("max_dimension")
    return {"ok": True, "languages": [str(tag) for tag in tags],
            "route": route,
            "max_dimension": int(maxdim) if isinstance(maxdim, int)
            else None}


# ---------------------------------------------------------------------------
# the process tree: one call at a time, the whole tree dies on the
# timeout and on the stop (the same measured shapes the Scratch Run
# page rides: POSIX kills the new session's whole group, Windows walks
# the tree with taskkill /T /F).
# ---------------------------------------------------------------------------

_CREATE_NEW_PROCESS_GROUP = 0x200


def _kill_tree(popen, windows):
    """Kill one process and its children, synchronously enough for the
    caller's next ``wait()`` to be final.  The mechanics ride the
    running OS the spawn rode: the POSIX group kill needs
    ``os.getpgid`` (it does not exist on Windows) and a call that
    reaches this shape without it ends the direct child instead."""
    try:
        if popen.poll() is not None:
            return
        if windows:
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(popen.pid)],
                capture_output=True, timeout=15)
        elif hasattr(os, "getpgid"):
            try:
                group = os.getpgid(popen.pid)
            except ProcessLookupError:
                return
            os.killpg(group, signal.SIGKILL)
        else:
            popen.kill()
    except (OSError, subprocess.SubprocessError, ValueError):
        pass


def _run_call(argv, env, timeout_s, runner=None):
    """One script call: the process runs with its streams silenced
    (the files are the contract) and answers ``ok`` when it finishes
    inside the budget, ``timeout`` when the tree died on it.  The
    runner tracks the live process so a stop from any thread kills
    the whole tree."""
    windows = sys.platform.startswith("win")
    if windows:
        popen = subprocess.Popen(
            argv, env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=_CREATE_NEW_PROCESS_GROUP)
    else:
        popen = subprocess.Popen(
            argv, env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True)
    if runner is not None:
        with runner._lock:
            if runner._stopped:
                # a stop arrived before the process started
                _kill_tree(popen, windows)
            runner._popen = popen
    try:
        popen.wait(timeout=timeout_s)
        return "ok"
    except subprocess.TimeoutExpired:
        _kill_tree(popen, windows)
        popen.wait()
        return "timeout"
    finally:
        if runner is not None:
            with runner._lock:
                runner._popen = None


# ---------------------------------------------------------------------------
# the runner: one fresh temporary folder per run, one script call per
# page, the outputs written all at once or not at all.  No Qt.
# ---------------------------------------------------------------------------

class OcrRunner:
    """One run of one operation.  ``run()`` blocks (the GUI calls it
    on a worker thread); ``kill()`` stops the running call from any
    thread and is safe before and after the run.

    The job dictionary carries the operation the page collected:
    ``{"op": "raster", "src", "out_dir", "ranges_text", "dpi"}`` or
    ``{"op": "ocr", "src", "out_dir", "ranges_text", "language"}``.
    The result dictionary carries the closed word (``None`` on
    success), the route, the OS version, the language and the rows
    (the page number, the dims or the char count, the file name and
    the sha256 - the recognized text never rides the result).  On
    macOS the OCR route resolves at run time: the compiled Vision
    helper (``vision-swift``) when the compiler is there, the JXA
    script's English-only OCR (``vision-jxa``) when it is not; the
    helper's cache folder rides ``cache_dir`` (the settings home's
    own folder when ``None``).
    """

    def __init__(self, job, system=None, env_base=None, timeout_s=None,
                 cache_dir=None):
        self.job = job
        self.system = _resolve_system(system)
        self.timeout_s = CALL_TIMEOUT_S if timeout_s is None \
            else int(timeout_s)
        self.env_base = os.environ if env_base is None else env_base
        self.route = ocr_support(self.system)
        self.cache_dir = Path(cache_dir) if cache_dir is not None \
            else (default_cache_dir() if self.system == "Darwin"
                  else None)
        # the env and the plan ride the job's own system; the spawn
        # and the kill ride the running OS (they only differ in the
        # tests that pin the pure plans)
        self.windows = self.system == "Windows"
        self._stopped = False
        self._popen = None
        self._lock = threading.Lock()

    # -- the stop --------------------------------------------------------

    def kill(self):
        """Stop the running call's whole process tree (any thread, any
        time).  The kill rides the running OS the spawn rode - the
        job's own system decides the plan, never the kill (a Darwin
        job stopped on the Windows runner dies with the tree walk)."""
        with self._lock:
            self._stopped = True
            popen, self._popen = self._popen, None
        if popen is not None:
            _kill_tree(popen, sys.platform.startswith("win"))

    def _stopped_now(self):
        with self._lock:
            return self._stopped

    # -- the pieces ------------------------------------------------------

    def _call(self, argv, tmp_dir, compile=False, devdir=None):
        """One script call inside the budget; ``timeout`` answers when
        the tree died on the budget.  The compile call rides the
        compiler's own environment (the toolchain's SDK seats, and the
        probed developer directory where the parent names none); the
        scripts keep the plain allowlist."""
        env = build_compile_env(self.env_base, tmp_dir, devdir) \
            if compile else build_env(self.env_base, self.windows,
                                      tmp_dir)
        return _run_call(argv, env, self.timeout_s, runner=self)

    def _fail(self, result, word):
        result["word"] = word
        return result

    # -- the run ---------------------------------------------------------

    def run(self):
        """The whole run: decide the route, check the input, plan the
        outputs, call the OS once per page, write everything at the
        end.  Returns the result dictionary."""
        result = {"word": None, "route": None, "system_version":
                  system_version(self.system), "language": None,
                  "rows": []}
        if self.route == "os_unsupported":
            return self._fail(result, "os_unsupported")
        if self.system == "Darwin":
            # the planned macOS route: the raster always rides the JXA
            # script (PDFKit), the OCR rides the compiled Vision helper
            # once it resolves at run time
            result["route"] = "vision-jxa" \
                if self.job.get("op") == "raster" else "vision-swift"
        else:
            result["route"] = self.route
        try:
            return self._run_checked(result)
        except ValueError as error:
            word = str(error)
            if word in RESULT_WORDS \
                    or word in sieve_tray_pdf.ERROR_WORDS:
                return self._fail(result, word)
            return self._fail(result, "failed")
        except OSError:
            return self._fail(result, "failed")

    def _swift_binary(self, tmp_dir):
        """The compiled Vision helper's path, or ``None``: a cache hit
        answers without any OS call; a miss probes ``xcode-select -p``,
        walks every swiftc seat that is a file (the developer
        directory's bin, the Xcode toolchain, the system shim), writes
        the source and compiles inside the budget, seat by seat, until
        one seat produces the binary.  The 2.31.0 main run measured
        the walk's own why: the toolchain seat that is a file does not
        carry the compile the shim carries on the same runner, so one
        resolved seat is not enough - a seat that answers without the
        binary hands the compile to the next real seat.  Every failure
        - no seat, every seat failed, timed-out or unspawnable
        - answers ``None`` and the run falls back to the JXA route."""
        if self.cache_dir is None:
            return None
        stem = swift_binary_stem(SWIFT_OCR_SOURCE)
        binary = Path(self.cache_dir) / stem
        if binary.exists():
            return str(binary)
        devdir = probe_swift_compiler(self.env_base, self.timeout_s)
        seats = real_swift_seats(swiftc_compiler_candidates(devdir))
        if not seats:
            return None
        if self._stopped_now():
            return None
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            source = Path(self.cache_dir) / SWIFT_SOURCE_NAME
            if not source.exists() or source.read_text(
                    encoding="utf-8") != SWIFT_OCR_SOURCE:
                source.write_text(SWIFT_OCR_SOURCE, encoding="utf-8",
                                  newline="\n")
        except OSError:
            return None
        building = binary.with_name(stem + ".building")
        for seat in seats:
            if self._stopped_now():
                return None
            try:
                building.unlink()
            except OSError:
                pass
            try:
                outcome = self._call(swiftc_argv(seat, source, building),
                                     tmp_dir, compile=True,
                                     devdir=devdir)
            except OSError:
                # the seat died between the check and the spawn: the
                # next real seat carries the compile, the same way a
                # failed answer does
                continue
            if outcome == "ok" and building.exists():
                try:
                    os.replace(building, binary)
                except OSError:
                    return None
                return str(binary)
            # the seat answered without the binary: the next real seat
            # carries the compile
        return None

    def _run_checked(self, result):
        src = Path(self.job["src"])
        out_dir = Path(self.job["out_dir"])
        op = self.job["op"]
        if src.suffix.lower() in IMAGE_INPUT_EXTS and op == "ocr":
            return self._ocr_image(result, src, out_dir)
        reader = _open_pdf(src)
        page_count = len(reader.pages)
        pages = sieve_tray_pdf.parse_page_ranges(
            self.job.get("ranges_text", ""), page_count)
        if op == "raster":
            return self._raster_pages(result, src, out_dir, pages,
                                      int(self.job.get("dpi",
                                                       DEFAULT_DPI)))
        return self._ocr_pages(result, src, out_dir, pages, reader)

    # -- raster: one page image per written page -------------------------

    def _raster_pages(self, result, src, out_dir, pages, dpi):
        stem = src.stem
        plans = [(page, Path(out_dir) / page_png_name(stem, page))
                 for page in pages]
        if any(target.exists() for _page, target in plans):
            return self._fail(result, "exists")
        tmp_dir = tempfile.mkdtemp(prefix="sieve-ocr-")
        try:
            return self._raster_in(result, plans, src, dpi, tmp_dir,
                                   out_dir)
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    def _raster_in(self, result, plans, src, dpi, tmp_dir, out_dir):
        scripts = _write_scripts(tmp_dir, self.system)
        script = scripts[SCRIPT_FILES[self.system][0]]
        done = []
        for page, target in plans:
            if self._stopped_now():
                return self._fail(result, "failed")
            png_path = Path(tmp_dir) / f"page-{page:03d}.png"
            status_path = Path(tmp_dir) / f"page-{page:03d}-status.json"
            argv = raster_argv(self.system, script, src, png_path,
                               page, dpi, status_path)
            outcome = self._call(argv, tmp_dir)
            status = _read_status(status_path)
            if outcome != "ok" or status is None or not status.get("ok"):
                word = "failed"
                if isinstance(status, dict) and not status.get("ok"):
                    word = status.get("error") or "failed"
                return self._fail(result, word if word in RESULT_WORDS
                                  else "failed")
            done.append((page, target, png_path,
                         [int(status.get("width", 0)),
                          int(status.get("height", 0))]))
        rows = []
        for page, target, png_path, dims in done:
            data = png_path.read_bytes()
            target.write_bytes(data)
            rows.append({"page": page, "dims": dims,
                         "file": target.name,
                         "sha256": _hash(data)})
        result["rows"] = rows
        return result

    # -- ocr: one text file per written page -----------------------------

    def _ocr_pages(self, result, src, out_dir, pages, reader):
        stem = src.stem
        plans = [(page, Path(out_dir) / page_txt_name(stem, page))
                 for page in pages]
        if any(target.exists() for _page, target in plans):
            return self._fail(result, "exists")
        if self.windows:
            # the Windows engine's own image limit, checked before any
            # call (the script's own guard stays the backstop)
            for page in pages:
                box = reader.pages[page - 1].mediabox
                dims = raster_dimensions(DEFAULT_DPI, float(box.width),
                                         float(box.height))
                if max(dims) > WINDOWS_MAX_IMAGE_DIMENSION:
                    return self._fail(result, "image_too_large")
        tmp_dir = tempfile.mkdtemp(prefix="sieve-ocr-")
        try:
            return self._ocr_in(result, plans, src, tmp_dir, out_dir)
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    def _ocr_in(self, result, plans, src, tmp_dir, out_dir):
        scripts = _write_scripts(tmp_dir, self.system)
        script = scripts[SCRIPT_FILES[self.system][-1]]
        lang = str(self.job.get("language", "") or "")
        if not lang:
            return self._fail(result, "language_missing")
        result["language"] = lang
        binary = None
        if self.system == "Darwin":
            binary = self._swift_binary(tmp_dir)
            result["route"] = "vision-swift" if binary is not None \
                else "vision-jxa"
            if self._stopped_now():
                return self._fail(result, "failed")
            if binary is None and not lang.lower().startswith("en"):
                # no compiler: the JXA route answers English only (the
                # measured garbling), the rest says the closed word
                return self._fail(result, "runtime_missing")
        else:
            result["route"] = self.route
        done = []
        for page, target in plans:
            if self._stopped_now():
                return self._fail(result, "failed")
            image_path = Path(tmp_dir) / f"page-{page:03d}.png"
            raster_status = Path(tmp_dir) / f"page-{page:03d}-rs.json"
            argv = raster_argv(self.system, scripts[
                SCRIPT_FILES[self.system][0]], src, image_path, page,
                DEFAULT_DPI, raster_status)
            outcome = self._call(argv, tmp_dir)
            status = _read_status(raster_status)
            if outcome != "ok" or status is None or not status.get("ok"):
                word = "failed"
                if isinstance(status, dict) and not status.get("ok"):
                    word = status.get("error") or "failed"
                return self._fail(result, word if word in RESULT_WORDS
                                  else "failed")
            text_path = Path(tmp_dir) / f"page-{page:03d}.txt"
            ocr_status = Path(tmp_dir) / f"page-{page:03d}-os.json"
            if binary is not None:
                argv = swift_ocr_argv(binary, image_path, lang,
                                      text_path, ocr_status)
            else:
                argv = ocr_argv(self.system, script, image_path, lang,
                                text_path, ocr_status)
            outcome = self._call(argv, tmp_dir)
            status = _read_status(ocr_status)
            if outcome != "ok" or status is None or not status.get("ok"):
                word = "failed"
                if isinstance(status, dict) and not status.get("ok"):
                    word = status.get("error") or "failed"
                return self._fail(result, word if word in RESULT_WORDS
                                  else "failed")
            done.append((page, target, text_path))
        rows = []
        for page, target, text_path in done:
            text = _read_result(text_path)
            data = (text.rstrip("\r\n") + "\n").encode("utf-8")
            target.write_bytes(data)
            rows.append({"page": page, "chars": text_chars(text),
                         "file": target.name, "sha256": _hash(data)})
        result["rows"] = rows
        return result

    # -- ocr of one image file -------------------------------------------

    def _ocr_image(self, result, src, out_dir):
        target = Path(out_dir) / image_txt_name(src.stem)
        if target.exists():
            return self._fail(result, "exists")
        lang = str(self.job.get("language", "") or "")
        if not lang:
            return self._fail(result, "language_missing")
        result["language"] = lang
        tmp_dir = tempfile.mkdtemp(prefix="sieve-ocr-")
        try:
            binary = None
            if self.system == "Darwin":
                binary = self._swift_binary(tmp_dir)
                result["route"] = "vision-swift" if binary is not None \
                    else "vision-jxa"
                if self._stopped_now():
                    return self._fail(result, "failed")
                if binary is None and not lang.lower().startswith("en"):
                    return self._fail(result, "runtime_missing")
            else:
                result["route"] = self.route
            scripts = _write_scripts(tmp_dir, self.system)
            script = scripts[SCRIPT_FILES[self.system][-1]]
            if self._stopped_now():
                return self._fail(result, "failed")
            text_path = Path(tmp_dir) / "image.txt"
            status_path = Path(tmp_dir) / "image-status.json"
            if binary is not None:
                argv = swift_ocr_argv(binary, src, lang, text_path,
                                      status_path)
            else:
                argv = ocr_argv(self.system, script, src, lang,
                                text_path, status_path)
            outcome = self._call(argv, tmp_dir)
            status = _read_status(status_path)
            if outcome != "ok" or status is None or not status.get("ok"):
                word = "failed"
                if isinstance(status, dict) and not status.get("ok"):
                    word = status.get("error") or "failed"
                return self._fail(result, word if word in RESULT_WORDS
                                  else "failed")
            text = _read_result(text_path)
            data = (text.rstrip("\r\n") + "\n").encode("utf-8")
            target.write_bytes(data)
            result["rows"] = [{"page": None, "chars": text_chars(text),
                               "file": target.name, "sha256": _hash(data)}]
            return result
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)


def _hash(data):
    """The sha256 hex digest of one output's bytes."""
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# the status line: the route word, the OS version and the language the
# run rode (the recognized text never shows - the output files do).
# Pure.
# ---------------------------------------------------------------------------

def format_status(result, tr_fn):
    """The one-line status the page shows under the table: the route,
    the OS version and the language, in the closed words' display
    forms."""
    parts = []
    route = result.get("route")
    key = route_display_key(route)
    parts.append(tr_fn(key) if key else (route or ""))
    version = result.get("system_version")
    if version:
        parts.append(version)
    language = result.get("language")
    if language:
        parts.append(language)
    return " / ".join(part for part in parts if part)

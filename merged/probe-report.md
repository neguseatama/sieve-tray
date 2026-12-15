# Probe report: the OS page raster and the OCR

## linux
- input {"kind": "input", "ok": true, "truth": {"page1": "SIEVE 2026", "page2": "篩の観測", "latin_font": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "ja_font": "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "page_px": [1275, 1650], "page_px_low": [638, 825], "dpi": 15
- tools {"kind": "tools", "present": {"pdftoppm": false, "pdftocairo": false, "gs": false, "convert": false, "tesseract": false}, "note": "present on this machine out of the box; the Linux runner is outside the product target set"}
- raster pdftoppm page None ok=False sha_equal=None px=None error: tool not present
- raster pdftocairo page None ok=False sha_equal=None px=None error: tool not present
- raster gs page None ok=False sha_equal=None px=None error: tool not present
- raster convert page None ok=False sha_equal=None px=None error: tool not present
- env {"kind": "env", "os_name": "Linux-7.0.0-1020-azure-x86_64-with-glibc2.43", "python": "3.14.4", "poppler_version": null, "gs_version": null, "tesseract_version": null}

## macos-arm64
- input {"kind": "input", "ok": true, "truth": {"page1": "SIEVE 2026", "page2": "篩の観測", "latin_font": "/System/Library/Fonts/Supplemental/Arial.ttf", "ja_font": "/System/Library/Fonts/Hiragino Sans GB.ttc", "page_px": [1275, 1650], "page_px_low": [638, 825], "dpi": 150}}
- swift-compile {"kind": "swift-compile", "ok": false, "seconds": 20.738, "error": ".0 31 | let size = NSSize(width: bounds.width * scale, height: bounds.height * scale) 32 | guard let image = page.thumbnail(of: size, for: .mediaBox) else { | `- error: initializer for conditional binding must ha
- swift-interpreter-langs {"kind": "swift-interpreter-langs", "ok": false, "seconds": 11.375, "supported": null, "error": ".0 31 | let size = NSSize(width: bounds.width * scale, height: bounds.height * scale) 32 | guard let image = page.thumbnail(of: size, for: .mediaBox) else { | `- error: initializer fo
- uncaught {"kind": "uncaught", "ok": false, "error": "TypeError: probe.<locals>.jxa_cmd() missing 1 required positional argument: 'target'"}

## macos-intel
- input {"kind": "input", "ok": true, "truth": {"page1": "SIEVE 2026", "page2": "篩の観測", "latin_font": "/System/Library/Fonts/Supplemental/Arial.ttf", "ja_font": "/System/Library/Fonts/Hiragino Sans GB.ttc", "page_px": [1275, 1650], "page_px_low": [638, 825], "dpi": 150}}
- swift-compile {"kind": "swift-compile", "ok": false, "seconds": 26.128, "error": ".0 31 | let size = NSSize(width: bounds.width * scale, height: bounds.height * scale) 32 | guard let image = page.thumbnail(of: size, for: .mediaBox) else { | `- error: initializer for conditional binding must ha
- swift-interpreter-langs {"kind": "swift-interpreter-langs", "ok": false, "seconds": 14.473, "supported": null, "error": ".0 31 | let size = NSSize(width: bounds.width * scale, height: bounds.height * scale) 32 | guard let image = page.thumbnail(of: size, for: .mediaBox) else { | `- error: initializer fo
- uncaught {"kind": "uncaught", "ok": false, "error": "TypeError: probe.<locals>.jxa_cmd() missing 1 required positional argument: 'target'"}

## windows
- input {"kind": "input", "ok": true, "truth": {"page1": "SIEVE 2026", "page2": "篩の観測", "latin_font": "C:\\Windows\\Fonts\\arial.ttf", "ja_font": "C:\\Windows\\Fonts\\YuGothR.ttc", "page_px": [1275, 1650], "page_px_low": [638, 825], "dpi": 150}}
- raster winrt-data-pdf page 1 ok=True sha_equal=True px=[1275, 1650] 
- raster winrt-data-pdf page 2 ok=True sha_equal=True px=[1275, 1650] 
- raster winrt-data-pdf-pwsh7 page 1 ok=False sha_equal=False px=None error: [31;1mpdf2png.ps1: [31;1mUnable to find type [Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf, ContentType=WindowsRuntime].[0m
- raster winrt-data-pdf-pwsh7 page 2 ok=False sha_equal=False px=None error: [31;1mpdf2png.ps1: [31;1mUnable to find type [Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf, ContentType=WindowsRuntime].[0m
- langs {"kind": "langs", "method": "winrt-media-ocr", "ok": true, "available": ["en-US"], "max_image_dimension": 10000}
- langs-chosen {"kind": "langs-chosen", "en": "en-US", "ja": "ja-JP", "ja_present": false, "user_languages_note": "TryCreateFromUserProfileLanguages is exercised by running ocr.ps1 without -LangTag"}
- lang-add {"kind": "lang-add", "ok": true, "output": "STATE \nADD-RESTART False\nSTATE", "error": null}
- langs {"kind": "langs", "method": "winrt-media-ocr-after-add", "ok": true, "available": ["en-US"], "max_image_dimension": 10000}
- ocr winrt-media-ocr page 1 langs=['en-US'] ok=True equal=True text='SIEVE 2026' 
- ocr winrt-media-ocr page 2 langs=['ja-JP'] ok=False equal=False text='' error: ERR: no OCR engine for 'ja-JP'
- ocr-user-profile-langs {"kind": "ocr-user-profile-langs", "ok": true, "text": "SIEVE 2026", "error": null}
- ocr winrt-media-ocr-pwsh7 page 1 langs=['en-US'] ok=False equal=False text='' error: 31;1m[0m[36;1m[36;1m[0m[36;1m[0m[36;1m | [31;1m ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~[0m [31;1m[0m[36;1m[36;1m[0m[36;1m[
- raster winrt-data-pdf page 1 ok=True sha_equal=True px=[638, 825] 
- ocr winrt-media-ocr page 1 langs=['ja-JP'] ok=False equal=False text='' error: ERR: no OCR engine for 'ja-JP'
- policy {"kind": "policy", "name": "execution-policy-list", "ok": false, "text": "", "error": "For more information, run 'Import-Module Microsoft.PowerShell.Security'. At line:1 char:1 + Get-ExecutionPolicy -List | Out-String + ~~~~~~~~~~~~~~~~~~~ + CategoryInfo : ObjectNotFound: (Get-Ex
- policy {"kind": "policy", "name": "plain-file-run-without-override", "ok": true, "text": "POLICY-TEST-OK", "error": null}
- env {"kind": "env", "os_name": "Windows-2025Server-10.0.26100-SP0", "python": "3.12.10", "is_admin": true, "powershell": "5.1.26100.33822", "pwsh": "7.6.10"}


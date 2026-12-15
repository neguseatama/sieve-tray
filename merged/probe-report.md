# Probe report: the OS page raster and the OCR

## linux
- input {"kind": "input", "ok": true, "truth": {"page1": "SIEVE 2026", "page2": "篩の観測", "latin_font": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "ja_font": "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "page_px": [1275, 1650], "page_px_low": [638, 825], "dpi": 15
- tools {"kind": "tools", "present": {"pdftoppm": false, "pdftocairo": false, "gs": false, "convert": false, "tesseract": false}, "note": "these tools ship on desktop Linux out of the box; this runner image carries none of them, and the Linux runner is outside the product target set"}
- raster pdftoppm page None ok=False sha_equal=None px=None error: tool not present
- raster pdftocairo page None ok=False sha_equal=None px=None error: tool not present
- raster gs page None ok=False sha_equal=None px=None error: tool not present
- raster convert page None ok=False sha_equal=None px=None error: tool not present
- env {"kind": "env", "os_name": "Linux-7.0.0-1020-azure-x86_64-with-glibc2.43", "python": "3.14.4", "poppler_version": null, "gs_version": null, "tesseract_version": null}

## macos-arm64
- input {"kind": "input", "ok": true, "truth": {"page1": "SIEVE 2026", "page2": "篩の観測", "latin_font": "/System/Library/Fonts/Supplemental/Arial.ttf", "ja_font": "/System/Library/Fonts/Hiragino Sans GB.ttc", "page_px": [1275, 1650], "page_px_low": [638, 825], "dpi": 150}}
- swift-compile {"kind": "swift-compile", "variant": "cgpdf", "ok": false, "seconds": 18.508, "error": ":58:18: note: 'CGPDFPageGetBoxRect' was obsoleted in Swift 3 56 | or `box' is not a valid CGPDFBox. */ 57 | 58 | CG_EXTERN CGRect CGPDFPageGetBoxRect(CGPDFPageRef cg_nullable page, CGPDFBox bo
- swift-compile {"kind": "swift-compile", "variant": "pdfkit", "ok": true, "seconds": 2.747, "error": null}
- swift-compile {"kind": "swift-compile", "variant": "cgpdf-url", "ok": false, "seconds": 1.14, "error": ":58:18: note: 'CGPDFPageGetBoxRect' was obsoleted in Swift 3 56 | or `box' is not a valid CGPDFBox. */ 57 | 58 | CG_EXTERN CGRect CGPDFPageGetBoxRect(CGPDFPageRef cg_nullable page, CGPDFBox 
- swift-compile {"kind": "swift-compile", "variant": "cgpdf-overlay", "ok": false, "seconds": 1.038, "error": "GPDFPage' has no member 'Box' 89 | // The Swift overlay spelling with the fully qualified nested 90 | // enum, kept for the record. 91 | return page.getBoxRect(CGPDFPage.Box.mediaBox) |
- raster jxa-pdfkit page 1 ok=True sha_equal=True px=[1275, 1650] 
- raster jxa-pdfkit page 2 ok=True sha_equal=True px=[1275, 1650] 
- raster swift-pdfkit page 1 ok=True sha_equal=True px=[1275, 1650] 
- raster swift-pdfkit page 2 ok=True sha_equal=True px=[1275, 1650] 
- raster sips page 1 ok=True sha_equal=True px=[612, 792] 
- raster sips page 2 ok=False sha_equal=None px=None error: renders the first page only - not attempted
- raster qlmanage page 1 ok=True sha_equal=True px=[1275, 1650] 
- raster qlmanage page 2 ok=False sha_equal=None px=None error: renders the first page only - not attempted
- langs {"kind": "langs", "method": "jxa-vision", "ok": true, "supported": ["en-US", "fr-FR", "it-IT", "de-DE", "es-ES", "pt-BR", "zh-Hans", "zh-Hant", "yue-Hans", "yue-Hant", "ko-KR", "ja-JP", "ru-RU", "uk-UA", "th-TH", "vi-VT", "ar-SA", "ars-SA"]}
- langs {"kind": "langs", "method": "swift-vision", "ok": true, "supported": ["en-US", "fr-FR", "it-IT", "de-DE", "es-ES", "pt-BR", "zh-Hans", "zh-Hant", "yue-Hans", "yue-Hant", "ko-KR", "ja-JP", "ru-RU", "uk-UA", "th-TH", "vi-VT", "ar-SA", "ars-SA"]}
- langs-chosen {"kind": "langs-chosen", "en": "en-US", "ja": "ja-JP", "ja_present": true}
- ocr jxa-vision page 1 langs=['en-US'] ok=True equal=True text='SIEVE 2026' 
- ocr swift-vision page 1 langs=['en-US'] ok=True equal=True text='SIEVE 2026' 
- ocr jxa-vision page 2 langs=['ja-JP'] ok=True equal=True text='ffjQtR:EIJ' 
- ocr swift-vision page 2 langs=['ja-JP'] ok=True equal=True text='篩の観測' 
- raster jxa-pdfkit page 1 ok=True sha_equal=True px=[638, 825] 
- ocr jxa-vision page 1 langs=['ja-JP'] ok=True equal=True text='ffj(T)tR:giJ' 
- ocr swift-vision page 1 langs=['ja-JP'] ok=True equal=True text='篩の観測' 
- env {"kind": "env", "os_name": "Darwin 15.8.3", "arch": "arm64", "python": "3.15.2", "xcode_select": "/Applications/Xcode_16.4.app/Contents/Developer", "swiftc": "Apple Swift version 6.1.2 (swiftlang-6.1.2.1.2 clang-1700.0.13.5)"}

## macos-intel
- input {"kind": "input", "ok": true, "truth": {"page1": "SIEVE 2026", "page2": "篩の観測", "latin_font": "/System/Library/Fonts/Supplemental/Arial.ttf", "ja_font": "/System/Library/Fonts/Hiragino Sans GB.ttc", "page_px": [1275, 1650], "page_px_low": [638, 825], "dpi": 150}}
- swift-compile {"kind": "swift-compile", "variant": "cgpdf", "ok": false, "seconds": 37.01, "error": ":58:18: note: 'CGPDFPageGetBoxRect' was obsoleted in Swift 3 56 | or `box' is not a valid CGPDFBox. */ 57 | 58 | CG_EXTERN CGRect CGPDFPageGetBoxRect(CGPDFPageRef cg_nullable page, CGPDFBox box
- swift-compile {"kind": "swift-compile", "variant": "pdfkit", "ok": true, "seconds": 4.196, "error": null}
- swift-compile {"kind": "swift-compile", "variant": "cgpdf-url", "ok": false, "seconds": 1.244, "error": ":58:18: note: 'CGPDFPageGetBoxRect' was obsoleted in Swift 3 56 | or `box' is not a valid CGPDFBox. */ 57 | 58 | CG_EXTERN CGRect CGPDFPageGetBoxRect(CGPDFPageRef cg_nullable page, CGPDFBox
- swift-compile {"kind": "swift-compile", "variant": "cgpdf-overlay", "ok": false, "seconds": 1.131, "error": "GPDFPage' has no member 'Box' 89 | // The Swift overlay spelling with the fully qualified nested 90 | // enum, kept for the record. 91 | return page.getBoxRect(CGPDFPage.Box.mediaBox) |
- raster jxa-pdfkit page 1 ok=True sha_equal=True px=[1275, 1650] 
- raster jxa-pdfkit page 2 ok=True sha_equal=True px=[1275, 1650] 
- raster swift-pdfkit page 1 ok=True sha_equal=True px=[1275, 1650] 
- raster swift-pdfkit page 2 ok=True sha_equal=True px=[1275, 1650] 
- raster sips page 1 ok=True sha_equal=True px=[612, 792] 
- raster sips page 2 ok=False sha_equal=None px=None error: renders the first page only - not attempted
- raster qlmanage page 1 ok=True sha_equal=True px=[1275, 1650] 
- raster qlmanage page 2 ok=False sha_equal=None px=None error: renders the first page only - not attempted
- langs {"kind": "langs", "method": "jxa-vision", "ok": true, "supported": ["en-US", "fr-FR", "it-IT", "de-DE", "es-ES", "pt-BR", "zh-Hans", "zh-Hant", "yue-Hans", "yue-Hant", "ko-KR", "ja-JP", "ru-RU", "uk-UA", "th-TH", "vi-VT", "ar-SA", "ars-SA"]}
- langs {"kind": "langs", "method": "swift-vision", "ok": true, "supported": ["en-US", "fr-FR", "it-IT", "de-DE", "es-ES", "pt-BR", "zh-Hans", "zh-Hant", "yue-Hans", "yue-Hant", "ko-KR", "ja-JP", "ru-RU", "uk-UA", "th-TH", "vi-VT", "ar-SA", "ars-SA"]}
- langs-chosen {"kind": "langs-chosen", "en": "en-US", "ja": "ja-JP", "ja_present": true}
- ocr jxa-vision page 1 langs=['en-US'] ok=True equal=True text='SIEVE 2026' 
- ocr swift-vision page 1 langs=['en-US'] ok=True equal=True text='SIEVE 2026' 
- ocr jxa-vision page 2 langs=['ja-JP'] ok=True equal=True text='ffjcf)tR:BIJ' 
- ocr swift-vision page 2 langs=['ja-JP'] ok=True equal=True text='篩の観測' 
- raster jxa-pdfkit page 1 ok=True sha_equal=True px=[638, 825] 
- ocr jxa-vision page 1 langs=['ja-JP'] ok=True equal=True text='Rffja)IR:BIJ' 
- ocr swift-vision page 1 langs=['ja-JP'] ok=True equal=True text='篩の観測' 
- env {"kind": "env", "os_name": "Darwin 15.8.3", "arch": "x86_64", "python": "3.14.7", "xcode_select": "/Applications/Xcode_16.4.app/Contents/Developer", "swiftc": "Apple Swift version 6.1.2 (swiftlang-6.1.2.1.2 clang-1700.0.13.5)"}

## windows
- input {"kind": "input", "ok": true, "truth": {"page1": "SIEVE 2026", "page2": "篩の観測", "latin_font": "C:\\Windows\\Fonts\\arial.ttf", "ja_font": "C:\\Windows\\Fonts\\YuGothR.ttc", "page_px": [1275, 1650], "page_px_low": [638, 825], "dpi": 150}}
- raster winrt-data-pdf page 1 ok=True sha_equal=True px=[1275, 1650] 
- raster winrt-data-pdf page 2 ok=True sha_equal=True px=[1275, 1650] 
- raster winrt-data-pdf-pwsh7 page 1 ok=False sha_equal=False px=None error: [31;1mpdf2png.ps1: [31;1mUnable to find type [Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf, ContentType=WindowsRuntime].[0m
- raster winrt-data-pdf-pwsh7 page 2 ok=False sha_equal=False px=None error: [31;1mpdf2png.ps1: [31;1mUnable to find type [Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf, ContentType=WindowsRuntime].[0m
- langs {"kind": "langs", "method": "winrt-media-ocr", "ok": true, "available": ["en-US"], "max_image_dimension": 10000}
- langs-chosen {"kind": "langs-chosen", "en": "en-US", "ja": "ja-JP", "ja_present": false, "user_languages_note": "TryCreateFromUserProfileLanguages is exercised by running ocr.ps1 without -LangTag"}
- lang-add {"kind": "lang-add", "ok": true, "output": "FOUND Language.OCR~~~ja-JP~0.0.1.0 NotPresent\nSTATE \nADD-RESTART False\nSTATE", "error": null}
- langs {"kind": "langs", "method": "winrt-media-ocr-after-add", "ok": true, "available": ["en-US"], "max_image_dimension": 10000}
- ocr winrt-media-ocr page 1 langs=['en-US'] ok=True equal=True text='SIEVE 2026' 
- ocr winrt-media-ocr page 2 langs=['ja-JP'] ok=False equal=False text='' error: ERR: no OCR engine for 'ja-JP'
- ocr-user-profile-langs {"kind": "ocr-user-profile-langs", "ok": true, "text": "SIEVE 2026", "error": null}
- ocr winrt-media-ocr-pwsh7 page 1 langs=['en-US'] ok=False equal=False text='' error: 31;1m[0m[36;1m[36;1m[0m[36;1m[0m[36;1m | [31;1m ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~[0m [31;1m[0m[36;1m[36;1m[0m[36;1m[
- raster winrt-data-pdf page 1 ok=True sha_equal=True px=[638, 825] 
- ocr winrt-media-ocr page 1 langs=['ja-JP'] ok=False equal=False text='' error: ERR: no OCR engine for 'ja-JP'
- policy {"kind": "policy", "name": "execution-policy-list", "ok": true, "text": "REG HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\PowerShell\\ExecutionPolicy = <not set>\nREG HKLM:\\SOFTWARE\\Microsoft\\PowerShell\\1\\ShellIds\\Microsoft.PowerShell = Unrestricted\nREG HKCU:\\SOFTWARE\\
- policy {"kind": "policy", "name": "security-module-import", "ok": false, "text": "IMPORT-ERR: The following error occurred while loading the extended type data file: Error in TypeData \"System.Security.AccessControl.ObjectSecurity\": The member AuditToString is already present.\nError i
- policy {"kind": "policy", "name": "security-module-import-system-path", "ok": true, "text": "IMPORT-OK\n\n        Scope ExecutionPolicy\n        ----- ---------------\nMachinePolicy       Undefined\n   UserPolicy       Undefined\n      Process       Undefined\n  CurrentUser       Undefi
- policy {"kind": "policy", "name": "plain-file-run-without-override", "ok": true, "text": "POLICY-TEST-OK", "error": null}
- env {"kind": "env", "os_name": "Windows-2025Server-10.0.26100-SP0", "python": "3.12.10", "is_admin": true, "powershell": "5.1.26100.33822", "pwsh": "7.6.10"}


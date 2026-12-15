# Probe report: the OS page raster and the OCR

## linux
- input {"kind": "input", "ok": false, "error": "no candidate font renders ['篩', 'の', '観', '測']"}

## macos-intel
no records

## windows
- input {"kind": "input", "ok": true, "truth": {"page1": "SIEVE 2026", "page2": "篩の観測", "latin_font": "C:\\Windows\\Fonts\\arial.ttf", "ja_font": "C:\\Windows\\Fonts\\YuGothR.ttc", "page_px": [1275, 1650], "page_px_low": [638, 825], "dpi": 150}}
- input {"kind": "input", "ok": false, "error": "'charmap' codec can't encode characters in position 80-83: character maps to <undefined>"}


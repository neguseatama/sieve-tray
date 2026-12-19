---
title: Page Images & OCR
page: ocr
summary: Turns PDF pages into images and reads their text with the OS's own recognition.
order: 17
---

## What it can do

Every chosen PDF page writes one PNG, and the text of the chosen pages and of PNG and JPEG images reads through the OS's own text recognition. The recognition runs on the OS features inside your machine alone.

## How to use it

1. Choose a PDF or an image file with "Choose file..." (dropping a folder opens this screen too).
2. Decide the page ranges to image and the PNG resolution (75, 150, 200 or 300 dpi).
3. Pick the language to read (the list comes from the OS's language features).
4. Choose the output folder and run. While it runs, "Stop" ends it safely.

## Reading the results

- Page: the number of the page whose PNG was written.
- Characters / Dimensions: the number of characters of the read text, or the size of the written image.
- `sha256`: the checksum of the written file.
- On Linux: the screen says in one line that no standard recognition route exists.

## Tips

- The Japanese recognition depends on the OS's language features. When the language list misses Japanese, adding the language on the OS side widens the list.
- To split, merge or rotate the PDF itself, see [[pdf]].

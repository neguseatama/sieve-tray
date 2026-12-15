// The macOS probe: raster one PDF page to a PNG through PDFKit, or
// read the text of a PNG through Vision, or list the Vision text
// recognition languages.  Runs as
//   osascript -l JavaScript raster.jxa.js raster PDF PAGE PNG DPI
//   osascript -l JavaScript raster.jxa.js ocr PNG LANGS
//   osascript -l JavaScript raster.jxa.js langs
// PAGE is the one based page number.  The result is one line on
// stdout, one error line on failure.  LANGS is a comma separated
// BCP-47 list, for example en-US,ja-JP.

ObjC.import('Cocoa');
ObjC.import('Quartz');
ObjC.import('Vision');

// PDFDisplayBox mediaBox is 0 and the NSBitmapImageFileType png is 4.
var BOX_MEDIA = 0;
var FILE_TYPE_PNG = 4;

function fail(message) {
  throw new Error(message);
}

function thumbnailRep(image) {
  // On recent macOS PDFPage.thumbnail returns a PDFPageImage wrapper
  // instead of an NSImage; take the TIFF from whichever object
  // answers it.
  try {
    var rep = $.NSBitmapImageRep.imageRepWithData(image.TIFFRepresentation);
    if (!rep.isNil()) return rep;
  } catch (e) {}
  try {
    var rep = $.NSBitmapImageRep.imageRepWithData(
        image.image.TIFFRepresentation);
    if (!rep.isNil()) return rep;
  } catch (e) {}
  fail('no bitmap rep from the thumbnail');
  return null;
}

function rasterPage(pdfPath, pageNumber, outPath, dpi) {
  var doc = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(pdfPath));
  if (doc.isNil()) fail('PDFDocument init failed for ' + pdfPath);
  if (pageNumber > doc.pageCount) fail('page ' + pageNumber + ' out of range');
  // PDFKit pages are zero based and PAGE is the one based number.
  var page = doc.pageAtIndex(pageNumber - 1);
  var bounds = page.boundsForBox(BOX_MEDIA);
  var scale = dpi / 72.0;
  var size = $.NSMakeSize(bounds.size.width * scale,
                          bounds.size.height * scale);
  var image = page.thumbnailOfSizeForBox(size, BOX_MEDIA);
  if (image.isNil()) fail('thumbnailOfSizeForBox returned no image');
  var rep = thumbnailRep(image);
  var png = rep.representationUsingTypeProperties(FILE_TYPE_PNG,
                                                  $.NSDictionary.dictionary);
  if (!png.writeToFileAtomically(outPath, true)) {
    fail('PNG write failed for ' + outPath);
  }
  return 'OK ' + rep.pixelsWide + 'x' + rep.pixelsHigh;
}

function ocrPng(pngPath, langs) {
  var image = $.NSImage.alloc.initWithContentsOfFile(pngPath);
  if (image.isNil()) fail('NSImage init failed for ' + pngPath);
  var none = $();
  var cg = image.CGImageForProposedRectContextHints(none, none, none);
  if (cg.isNil()) fail('no CGImage from the PNG');
  var handler = $.VNImageRequestHandler.alloc.initWithCGImageOptions(
      cg, $.NSDictionary.dictionary);
  var request = $.VNRecognizeTextRequest.alloc.init;
  request.recognitionLevel = 1;  // VNRequestTextRecognitionLevelAccurate
  request.usesLanguageCorrection = false;
  request.recognitionLanguages = langs;
  var error = Ref();
  var done = handler.performRequestsError(
      $.NSArray.arrayWithObject(request), error);
  if (!done) {
    var text = '';
    try { text = error[0].localizedDescription.js; } catch (e) {}
    fail('performRequests failed: ' + text);
  }
  var observations = request.results;
  var lines = [];
  for (var i = 0; i < observations.count; i++) {
    var candidates = observations.objectAtIndex(i).topCandidates(1);
    if (candidates.count > 0) {
      lines.push(candidates.objectAtIndex(0).string.js);
    }
  }
  return lines.join('\n');
}

function supportedLanguages() {
  var request = $.VNRecognizeTextRequest.alloc.init;
  var error = Ref();
  var langs = request.supportedRecognitionLanguagesAndReturnError(error);
  if (langs.isNil()) fail('no supported language list');
  return ObjC.deepUnwrap(langs).join(',');
}

function run(argv) {
  var mode = argv[0];
  if (mode === 'raster') {
    return rasterPage(argv[1], parseInt(argv[2], 10), argv[3],
                      parseInt(argv[4], 10));
  }
  if (mode === 'ocr') {
    return ocrPng(argv[1], argv[2].split(','));
  }
  if (mode === 'langs') {
    return supportedLanguages();
  }
  fail('unknown mode ' + mode);
  return '';
}

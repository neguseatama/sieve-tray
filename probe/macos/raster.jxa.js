// The macOS probe: raster one PDF page to a PNG through PDFKit, or
// read the text of a PNG through Vision, or list the Vision text
// recognition languages.  Runs as
//   osascript -l JavaScript raster.jxa.js raster PDF PAGE PNG DPI
//   osascript -l JavaScript raster.jxa.js ocr PNG LANGS
//   osascript -l JavaScript raster.jxa.js langs
// PAGE is the one based page number.  The result is one line on
// stdout, one error line on failure.  LANGS is a comma separated
// BCP-47 list, for example en-US,ja-JP.  The OCR input goes through
// the ImageIO CG image source: the CGImage that
// NSImage.CGImageForProposedRectContextHints answers is a bare
// CoreFoundation object, and calling isNil() on it ended the earlier
// runs with a TypeError before Vision was ever reached.

ObjC.import('Cocoa');
ObjC.import('ImageIO');
ObjC.import('Quartz');
ObjC.import('Vision');

// PDFDisplayBox mediaBox is 0 and the NSBitmapImageFileType png is 4.
var BOX_MEDIA = 0;
var FILE_TYPE_PNG = 4;

function fail(message) {
  throw new Error(message);
}

function isNilRef(value) {
  // NSObject bridges answer isNil(); plain CoreFoundation returns
  // (CGImageRef and friends) do not carry it, so try the checks in
  // order and never call isNil() on a bare CF reference.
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

function thumbnailRep(image) {
  // On recent macOS PDFPage.thumbnail returns a PDFPageImage wrapper
  // instead of an NSImage; take the TIFF from whichever object
  // answers it.
  try {
    var rep = $.NSBitmapImageRep.imageRepWithData(image.TIFFRepresentation);
    if (!isNilRef(rep)) return rep;
  } catch (e) {}
  try {
    var rep = $.NSBitmapImageRep.imageRepWithData(
        image.image.TIFFRepresentation);
    if (!isNilRef(rep)) return rep;
  } catch (e) {}
  fail('no bitmap rep from the thumbnail');
  return null;
}

function rasterPage(pdfPath, pageNumber, outPath, dpi) {
  var doc = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(pdfPath));
  if (isNilRef(doc)) fail('PDFDocument init failed for ' + pdfPath);
  if (pageNumber > doc.pageCount) fail('page ' + pageNumber + ' out of range');
  // PDFKit pages are zero based and PAGE is the one based number.
  var page = doc.pageAtIndex(pageNumber - 1);
  var bounds = page.boundsForBox(BOX_MEDIA);
  var scale = dpi / 72.0;
  var size = $.NSMakeSize(bounds.size.width * scale,
                          bounds.size.height * scale);
  var image = page.thumbnailOfSizeForBox(size, BOX_MEDIA);
  if (isNilRef(image)) fail('thumbnailOfSizeForBox returned no image');
  var rep = thumbnailRep(image);
  var png = rep.representationUsingTypeProperties(FILE_TYPE_PNG,
                                                  $.NSDictionary.dictionary);
  if (!png.writeToFileAtomically(outPath, true)) {
    fail('PNG write failed for ' + outPath);
  }
  return 'OK ' + rep.pixelsWide + 'x' + rep.pixelsHigh;
}

function diag(message) {
  // The diagnostics go to the stderr; the stdout carries the one
  // line the orchestrator parses.
  try { console.error(message); } catch (err) { console.log(message); }
}

function setRecognitionLanguages(request, langs) {
  // The recognition languages must reach Vision for the Japanese
  // pages: the fourth round read the Japanese glyphs as ASCII
  // garbage through this JXA path while the same PNG sha256 through
  // the Swift engine read them fine, so the property assignment was
  // the suspect.  Try the bridging spellings in order and keep the
  // first one whose property readback equals the requested list.
  var strategies = [
    function () { request.recognitionLanguages = langs; },
    function () { request.recognitionLanguages = $(langs); },
    function () {
      var list = $.NSMutableArray.alloc.initWithCapacity(langs.length);
      for (var i = 0; i < langs.length; i++) {
        list.addObject(ObjC.wrap(langs[i]));
      }
      request.recognitionLanguages = list;
    },
    function () {
      // The separator round trip through NSString always bridges:
      // the JS string lands as an NSString and the split answers an
      // NSArray of NSString.
      request.recognitionLanguages =
          $.NSString.stringWithString(langs.join('\u0001'))
              .componentsSeparatedByString('\u0001');
    }
  ];
  for (var s = 0; s < strategies.length; s++) {
    try {
      strategies[s]();
      var readback = ObjC.deepUnwrap(request.recognitionLanguages);
      var same = Array.isArray(readback) &&
          readback.length === langs.length;
      for (var i = 0; same && i < langs.length; i++) {
        if (readback[i] !== langs[i]) same = false;
      }
      if (same) {
        diag('LANGS strategy-' + (s + 1) + ' readback ' +
             JSON.stringify(readback));
        return 'strategy-' + (s + 1);
      }
      diag('LANGS strategy-' + (s + 1) + ' readback mismatch ' +
           JSON.stringify(readback));
    } catch (err) {
      diag('LANGS strategy-' + (s + 1) + ' failed: ' + err.message);
    }
  }
  fail('no recognitionLanguages strategy applied the requested list');
}

function ocrPng(pngPath, langs) {
  // Read the PNG through the ImageIO CG image source instead of
  // NSImage: the CGImage return of CGImageForProposedRectContextHints
  // is a bare CoreFoundation object without isNil(), which ended the
  // earlier runs before Vision was ever reached.
  var source = $.CGImageSourceCreateWithURL(
      $.NSURL.fileURLWithPath(pngPath), $());
  if (isNilRef(source)) fail('CGImageSource init failed for ' + pngPath);
  var cg = $.CGImageSourceCreateImageAtIndex(source, 0, $());
  if (isNilRef(cg)) fail('no CGImage from the PNG');
  var handler = $.VNImageRequestHandler.alloc.initWithCGImageOptions(
      cg, $.NSDictionary.dictionary);
  var request = $.VNRecognizeTextRequest.alloc.init;
  request.recognitionLevel = 1;  // VNRequestTextRecognitionLevelAccurate
  request.usesLanguageCorrection = false;
  setRecognitionLanguages(request, langs);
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
  if (isNilRef(langs)) fail('no supported language list');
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

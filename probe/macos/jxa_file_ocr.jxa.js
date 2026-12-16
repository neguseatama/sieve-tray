// The file-handoff OCR measurement: recognize the text of one PNG
// through Vision and write the recognized text into a file the caller
// reads, never through the standard output.  Runs as
//   osascript -l JavaScript jxa_file_ocr.jxa.js PNG LANGS OUT VARIANTS
// OUT is the text file path; VARIANTS selects how the recognized
// NSString objects reach that file:
//   objc  the candidate strings stay NSString end to end: an NSArray
//         join through componentsJoinedByString and one
//         writeToFileAtomically UTF-8 - no JS string is ever built
//   js    each candidate rides the .js accessor into a JS string, the
//         lines join in JS, and the joined string bridges back through
//         stringWithString for the same UTF-8 file write
// The two variants exist to split the garbling the earlier probe saw
// on the Japanese page: the readback of recognitionLanguages was
// correct there, so the corruption sat in the string handoff between
// Vision's results and the script's output, and the file route with
// each direction pinned tells which move is safe for the product.

ObjC.import('Cocoa');
ObjC.import('ImageIO');
ObjC.import('Vision');

var NSUTF8 = 4;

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

function writeUtf8(nsString, path) {
  var error = Ref();
  var ok = nsString.writeToFileAtomicallyEncodingError(
      path, true, NSUTF8, error);
  if (!ok) fail('write failed for ' + path);
}

function ocrPngToTextFile(pngPath, langs, outPath, variant) {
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
  // The language list rides the bridge the probe measured as applied:
  // the NSArray built string by string, with the readback checked.
  var list = $.NSMutableArray.alloc.initWithCapacity(langs.length);
  for (var i = 0; i < langs.length; i++) {
    list.addObject(ObjC.wrap(langs[i]));
  }
  request.recognitionLanguages = list;
  var readback = ObjC.deepUnwrap(request.recognitionLanguages);
  if (!Array.isArray(readback) || readback.length !== langs.length) {
    fail('recognitionLanguages readback mismatch');
  }
  for (var i = 0; i < langs.length; i++) {
    if (readback[i] !== langs[i]) fail('readback carries ' + readback[i]);
  }
  var error = Ref();
  var done = handler.performRequestsError(
      $.NSArray.arrayWithObject(request), error);
  if (!done) {
    var message = '';
    try { message = error[0].localizedDescription.js; } catch (e) {}
    fail('performRequests failed: ' + message);
  }
  var observations = request.results;
  var joined = null;
  if (variant === 'objc') {
    // The strings stay NSString end to end.
    var lines = $.NSMutableArray.alloc.initWithCapacity(
        observations.count);
    for (var i = 0; i < observations.count; i++) {
      var candidates = observations.objectAtIndex(i).topCandidates(1);
      if (candidates.count > 0) {
        lines.addObject(candidates.objectAtIndex(0).string);
      }
    }
    joined = lines.componentsJoinedByString('\n');
  } else if (variant === 'js') {
    // The strings ride the .js accessor and bridge back.
    var jsLines = [];
    for (var i = 0; i < observations.count; i++) {
      var candidates = observations.objectAtIndex(i).topCandidates(1);
      if (candidates.count > 0) {
        jsLines.push(candidates.objectAtIndex(0).string.js);
      }
    }
    joined = $.NSString.stringWithString(jsLines.join('\n'));
  } else {
    fail('unknown variant ' + variant);
  }
  writeUtf8(joined, outPath);
  return 'OK ' + variant + ' ' + observations.count;
}

function run(argv) {
  var pngPath = argv[0];
  var langs = argv[1].split(',');
  var outPath = argv[2];
  var variant = argv[3];
  return ocrPngToTextFile(pngPath, langs, outPath, variant);
}

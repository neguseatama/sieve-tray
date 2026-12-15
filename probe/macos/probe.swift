// The macOS probe as one Swift script: raster one PDF page to a PNG
// through the Quartz CG PDF machinery or through PDFKit, read the
// text of a PNG through Vision, or list the Vision text recognition
// languages.  Compiled once with swiftc for the repeated runs, in up
// to three spellings of the page raster, and the orchestrator keeps
// the first one that builds:
//   swiftc probe.swift -o probe_swift_cgpdf
//   swiftc -D PROBE_PDFKIT probe.swift -o probe_swift_pdfkit
//   swiftc -D PROBE_CGPDF_OVERLAY probe.swift -o probe_swift_cgpdf-overlay
//   ./probe_swift_cgpdf raster PDF PAGE PNG DPI
//   ./probe_swift_cgpdf ocr PNG LANGS
//   ./probe_swift_cgpdf langs
// PAGE is the one based page number.  LANGS is a comma separated
// BCP-47 list, for example en-US,ja-JP.  The raster spellings exist
// because Swift 6.1.2 (Xcode 16.4) could not infer the contextual
// base of the bare .mediaBox on page.getBoxRect(.mediaBox), so the
// default variant calls the C function with the explicitly named
// CGPDFBox instead, one variant keeps the overlay spelling with the
// fully qualified CGPDFPage.Box for the record, and one variant
// leaves the Quartz CG machinery for the PDFKit thumbnail factory.

import AppKit
import CoreGraphics
import Foundation
import ImageIO
import PDFKit
import Vision

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(("error: " + message + "\n").data(using: .utf8)!)
    exit(1)
}

#if PROBE_PDFKIT
func raster(_ pdfPath: String, _ pageNumber: Int, _ outPath: String,
            _ dpi: Int) {
    guard let document = PDFDocument(url: URL(fileURLWithPath: pdfPath))
        else {
        fail("PDFDocument init failed for \(pdfPath)")
    }
    // PDFKit pages are zero based and PAGE is the one based page
    // number.
    guard let page = document.page(at: pageNumber - 1) else {
        fail("page \(pageNumber) out of range")
    }
    let box: CGRect = page.bounds(for: PDFDisplayBox.mediaBox)
    let scale = CGFloat(dpi) / 72.0
    let width = max(1, Int(box.width * scale))
    let height = max(1, Int(box.height * scale))
    // thumbnail(of:for:) answers a non optional NSImage on the macOS
    // 13 and later SDKs.
    let image = page.thumbnail(of: CGSize(width: CGFloat(width),
                                          height: CGFloat(height)),
                               for: PDFDisplayBox.mediaBox)
    guard let tiff = image.tiffRepresentation,
          let rep = NSBitmapImageRep(data: tiff) else {
        fail("no bitmap rep from the thumbnail")
    }
    guard let png = rep.representation(
        using: NSBitmapImageRep.FileType.png, properties: [:]) else {
        fail("no PNG data for \(outPath)")
    }
    do {
        try png.write(to: URL(fileURLWithPath: outPath))
    } catch {
        fail("PNG write failed for \(outPath): "
             + error.localizedDescription)
    }
    print("OK \(rep.pixelsWide)x\(rep.pixelsHigh)")
}
#else
func pageBounds(_ page: CGPDFPage) -> CGRect {
    #if PROBE_CGPDF_OVERLAY
    // The Swift overlay spelling with the fully qualified nested
    // enum, kept for the record.
    return page.getBoxRect(CGPDFPage.Box.mediaBox)
    #else
    // The C spelling with the explicitly named C enum.
    return CGPDFPageGetBoxRect(page, CGPDFBox.mediaBox)
    #endif
}

func raster(_ pdfPath: String, _ pageNumber: Int, _ outPath: String,
            _ dpi: Int) {
    guard let document = CGPDFDocument(
        url: URL(fileURLWithPath: pdfPath) as CFURL) else {
        // The Swift overlay obsoleted the C spelling
        // CGPDFDocumentCreateWithURL in favour of this factory.
        fail("CGPDFDocument init failed for \(pdfPath)")
    }
    // CGPDFDocument pages are one based and PAGE is the one based
    // page number.
    guard let page = document.page(at: pageNumber) else {
        fail("page \(pageNumber) out of range")
    }
    let box = pageBounds(page)
    let scale = CGFloat(dpi) / 72.0
    let width = max(1, Int(box.width * scale))
    let height = max(1, Int(box.height * scale))
    guard let context = CGContext(
        data: nil, width: width, height: height, bitsPerComponent: 8,
        bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(),
        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else {
        fail("no bitmap context for \(width)x\(height)")
    }
    // The image only page carries no background of its own, so fill
    // the bitmap white before the page drawing.
    context.setFillColor(CGColor(red: 1.0, green: 1.0, blue: 1.0,
                                alpha: 1.0))
    context.fill(CGRect(x: 0, y: 0, width: CGFloat(width),
                        height: CGFloat(height)))
    context.saveGState()
    context.scaleBy(x: scale, y: scale)
    context.translateBy(x: -box.origin.x, y: -box.origin.y)
    context.drawPDFPage(page)
    context.restoreGState()
    guard let image = context.makeImage() else {
        fail("no image from the bitmap context")
    }
    guard let destination = CGImageDestinationCreateWithURL(
        URL(fileURLWithPath: outPath) as CFURL,
        "public.png" as CFString, 1, nil) else {
        fail("no image destination for \(outPath)")
    }
    CGImageDestinationAddImage(destination, image, nil)
    guard CGImageDestinationFinalize(destination) else {
        fail("PNG write failed for \(outPath)")
    }
    print("OK \(width)x\(height)")
}
#endif

func ocr(_ pngPath: String, _ langs: [String]) {
    guard let image = NSImage(contentsOfFile: pngPath) else {
        fail("NSImage init failed for \(pngPath)")
    }
    guard let cg = image.cgImage(forProposedRect: nil, context: nil,
                                 hints: nil) else {
        fail("no CGImage from the PNG")
    }
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = false
    request.recognitionLanguages = langs
    do {
        try handler.perform([request])
    } catch {
        fail("perform failed: \(error.localizedDescription)")
    }
    var lines: [String] = []
    for observation in request.results ?? [] {
        if let top = observation.topCandidates(1).first {
            lines.append(top.string)
        }
    }
    print(lines.joined(separator: "\n"))
}

func supported() {
    let request = VNRecognizeTextRequest()
    do {
        let langs = try request.supportedRecognitionLanguages()
        print(langs.joined(separator: ","))
    } catch {
        fail("supportedRecognitionLanguages failed: \(error.localizedDescription)")
    }
}

let arguments = CommandLine.arguments
guard arguments.count >= 2 else { fail("usage: probe_swift raster|ocr|langs ...") }
switch arguments[1] {
case "raster":
    guard arguments.count == 6 else { fail("raster takes PDF PAGE PNG DPI") }
    raster(arguments[2], Int(arguments[3]) ?? 0, arguments[4],
           Int(arguments[5]) ?? 150)
case "ocr":
    guard arguments.count == 4 else { fail("ocr takes PNG LANGS") }
    ocr(arguments[2], arguments[3].split(separator: ",").map(String.init))
case "langs":
    supported()
default:
    fail("unknown mode \(arguments[1])")
}

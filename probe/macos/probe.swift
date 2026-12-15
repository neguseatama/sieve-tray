// The macOS probe as one Swift script: raster one PDF page to a PNG
// through PDFKit, read the text of a PNG through Vision, or list the
// Vision text recognition languages.  Compiled once with swiftc for
// the repeated runs:
//   swiftc probe.swift -o probe_swift && ./probe_swift raster PDF PAGE PNG DPI
//   ./probe_swift ocr PNG LANGS
//   ./probe_swift langs
// LANGS is a comma separated BCP-47 list, for example en-US,ja-JP.

import AppKit
import Foundation
import PDFKit
import Vision

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(("error: " + message + "\n").data(using: .utf8)!)
    exit(1)
}

func raster(_ pdfPath: String, _ pageIndex: Int, _ outPath: String,
            _ dpi: Int) {
    guard let document = PDFDocument(url: URL(fileURLWithPath: pdfPath)) else {
        fail("PDFDocument init failed for \(pdfPath)")
    }
    guard pageIndex < document.pageCount,
          let page = document.page(at: pageIndex) else {
        fail("page \(pageIndex) out of range")
    }
    let bounds = page.bounds(for: .mediaBox)
    let scale = CGFloat(dpi) / 72.0
    let size = NSSize(width: bounds.width * scale, height: bounds.height * scale)
    guard let image = page.thumbnail(of: size, for: .mediaBox) else {
        fail("thumbnail(of:for:) returned no image")
    }
    guard let tiff = image.tiffRepresentation,
          let rep = NSBitmapImageRep(data: tiff),
          let png = rep.representation(using: .png, properties: [:]) else {
        fail("no PNG data from the rendered page")
    }
    do {
        try png.write(to: URL(fileURLWithPath: outPath))
    } catch {
        fail("PNG write failed: \(error.localizedDescription)")
    }
    print("OK \(rep.pixelsWide)x\(rep.pixelsHigh)")
}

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

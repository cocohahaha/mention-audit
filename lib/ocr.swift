import Foundation
import Vision
import AppKit

// macOS Vision OCR. Long screenshots are sliced into horizontal bands and
// recognised band-by-band, because Vision downsamples very tall images and
// the text becomes unreadable. Output is reading-order text, one line per row.
// Usage: ocr <image-path>
guard CommandLine.arguments.count > 1 else {
    FileHandle.standardError.write("usage: ocr <image>\n".data(using: .utf8)!)
    exit(1)
}
let path = CommandLine.arguments[1]
guard let img = NSImage(contentsOfFile: path),
      let tiff = img.tiffRepresentation,
      let bmp = NSBitmapImageRep(data: tiff),
      let full = bmp.cgImage else {
    FileHandle.standardError.write("cannot read image: \(path)\n".data(using: .utf8)!)
    exit(2)
}

let W = full.width, H = full.height
let band = 2000      // band height in px
let overlap = 160    // overlap so lines are not cut in half

func ocr(_ cg: CGImage) -> [String] {
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.recognitionLanguages = ["zh-Hans", "en-US"]
    req.usesLanguageCorrection = true
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    do { try handler.perform([req]) } catch { return [] }
    return (req.results ?? [])
        .compactMap { obs -> (CGFloat, String)? in
            guard let s = obs.topCandidates(1).first?.string else { return nil }
            return (1 - obs.boundingBox.midY, s)
        }
        .sorted { $0.0 < $1.0 }
        .map { $0.1 }
}

var all: [String] = []
var y = 0
while y < H {
    let h = min(band, H - y)
    if let tile = full.cropping(to: CGRect(x: 0, y: y, width: W, height: h)) {
        all.append(contentsOf: ocr(tile))
    }
    if y + band >= H { break }
    y += band - overlap
}

var dedup: [String] = []
for line in all {
    let t = line.trimmingCharacters(in: .whitespaces)
    if t.isEmpty { continue }
    if dedup.last == t { continue }
    dedup.append(t)
}
print(dedup.joined(separator: "\n"))

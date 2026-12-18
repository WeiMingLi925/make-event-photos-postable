// The caller supplies one rectified PNG via stdin. Vision sees no agenda,
// filenames, or expected words. An empty array means manual review is needed.
import Foundation
import ImageIO
import Vision

private func readSlide() -> CGImage? {
    var data = Data()
    while true {
        let chunk = FileHandle.standardInput.readData(ofLength: 65536)
        if chunk.isEmpty { break }
        guard data.count + chunk.count <= 16 * 1024 * 1024 else { return nil }
        data.append(chunk)
    }
    guard data.starts(with: [137, 80, 78, 71, 13, 10, 26, 10]),
          let source = CGImageSourceCreateWithData(data as CFData, nil),
          CGImageSourceGetCount(source) == 1,
          let properties = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [CFString: Any],
          let width = properties[kCGImagePropertyPixelWidth] as? Int,
          let height = properties[kCGImagePropertyPixelHeight] as? Int,
          min(width, height) >= 32, width <= 4_000_000 / height else { return nil }
    return CGImageSourceCreateImageAtIndex(source, 0, nil)
}

private func transcribe(_ image: CGImage) throws -> [String] {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.recognitionLanguages = ["en-US", "zh-Hant"]
    request.usesLanguageCorrection = false
    try VNImageRequestHandler(cgImage: image, options: [:]).perform([request])
    guard let items = request.results, (2...128).contains(items.count) else { return [] }

    // Vision may return a time and the corresponding title as separate boxes.
    // Use the first box on each row as a fixed baseline to avoid chaining rows.
    typealias Fragment = (box: CGRect, text: String)
    var rows = [[Fragment]]()
    for item in items.sorted(by: { $0.boundingBox.midY > $1.boundingBox.midY }) {
        guard let candidate = item.topCandidates(1).first, candidate.confidence >= 0.9 else { return [] }
        let text = candidate.string.trimmingCharacters(in: .whitespaces)
        guard !text.isEmpty, text.utf8.count <= 1024,
              text.rangeOfCharacter(from: CharacterSet.controlCharacters.union(.newlines)) == nil
        else { return [] }
        let box = item.boundingBox
        if let anchor = rows.last?.first?.box,
           abs(anchor.midY - box.midY) < 0.45 * min(anchor.height, box.height) {
            rows[rows.count - 1].append((box, text))
        } else {
            rows.append([(box, text)])
        }
    }
    guard rows.count >= 2 else { return [] }
    var lines = [String]()
    for row in rows {
        let fragments = row.sorted { $0.box.minX < $1.box.minX }
        let line = fragments.map { $0.text }.joined(separator: " ")
        // Reject the whole transcript rather than discarding a weak line.
        guard line.filter({ $0.isLetter || $0.isNumber }).count >= 3 else { return [] }
        lines.append(line)
    }
    return lines
}

let lines = (try? readSlide().map(transcribe)) ?? []
FileHandle.standardOutput.write((try? JSONEncoder().encode(lines)) ?? Data("[]".utf8))

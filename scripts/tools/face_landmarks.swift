// face_landmarks.swift – điểm mốc khuôn mặt bằng Apple Vision (macOS, miễn phí, chạy trên máy).
// Dùng: face_landmarks <thư_mục_khung_jpg|png> <out.json>
// Ra JSON: {"frames": {"<tên file>": [ {"bbox":[x,y,w,h], "regions": {"faceContour":[[x,y],...], "leftEye":..., ...}} ]}}
// Toạ độ chuẩn hoá 0..1, gốc trên-trái (đã lật trục y).
import Foundation
import Vision
import AppKit

let a = CommandLine.arguments
guard a.count >= 3 else { print("Dùng: face_landmarks <thư_mục_khung> <out.json>"); exit(2) }
let dir = URL(fileURLWithPath: a[1])
let files = try FileManager.default.contentsOfDirectory(atPath: a[1]).filter { $0.hasSuffix(".jpg") || $0.hasSuffix(".png") }.sorted()
var out: [String: Any] = [:]
for f in files {
    guard let img = NSImage(contentsOf: dir.appendingPathComponent(f)),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { continue }
    let req = VNDetectFaceLandmarksRequest()
    let h = VNImageRequestHandler(cgImage: cg, options: [:])
    try? h.perform([req])
    var faces: [[String: Any]] = []
    for obs in req.results ?? [] {
        guard let lm = obs.landmarks else { continue }
        let bb = obs.boundingBox
        func pts(_ r: VNFaceLandmarkRegion2D?) -> [[Double]] {
            guard let r = r else { return [] }
            return r.normalizedPoints.map { p in
                [Double(bb.origin.x + p.x * bb.size.width), Double(1.0 - (bb.origin.y + p.y * bb.size.height))]
            }
        }
        let regions: [String: Any] = [
            "faceContour": pts(lm.faceContour), "leftEye": pts(lm.leftEye), "rightEye": pts(lm.rightEye),
            "leftEyebrow": pts(lm.leftEyebrow), "rightEyebrow": pts(lm.rightEyebrow),
            "nose": pts(lm.nose), "outerLips": pts(lm.outerLips), "innerLips": pts(lm.innerLips),
        ]
        faces.append(["bbox": [Double(bb.origin.x), Double(1.0 - bb.origin.y - bb.size.height), Double(bb.size.width), Double(bb.size.height)], "regions": regions])
    }
    out[f] = faces
}
let data = try JSONSerialization.data(withJSONObject: ["frames": out], options: [])
try data.write(to: URL(fileURLWithPath: a[2]))
print("xong \(files.count) khung -> \(a[2])")

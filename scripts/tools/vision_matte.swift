// vision_matte.swift – tách nền bằng Apple Vision (macOS 14+, chạy trên máy, miễn phí, không cần mạng/khóa).
// Dùng:
//   vision_matte image  <in.jpg|png> <out.png> [--mask-only] [--persons]   ảnh → PNG có alpha (hoặc mặt nạ xám)
//   vision_matte frames <in_video> <out_dir>   [--fps 30] [--scale 0.5] [--persons] [--start s] [--dur s]
//        → out_dir/m_00001.png … (mặt nạ xám 8-bit, cùng tỉ lệ khung, thu nhỏ theo --scale để nhanh)
// --persons: chỉ giữ NGƯỜI (VNGeneratePersonSegmentationRequest, nhanh, hợp video người nói); mặc định: vật thể/người tiền cảnh (VNGenerateForegroundInstanceMaskRequest).
import Foundation
import Vision
import CoreImage
import AVFoundation
import AppKit

let ctx = CIContext(options: [.useSoftwareRenderer: false])

func maskImage(for cg: CGImage, persons: Bool) throws -> CIImage {
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    if persons {
        let req = VNGeneratePersonSegmentationRequest()
        req.qualityLevel = .accurate
        req.outputPixelFormat = kCVPixelFormatType_OneComponent8
        try handler.perform([req])
        guard let pb = req.results?.first?.pixelBuffer else { throw NSError(domain: "matte", code: 2, userInfo: [NSLocalizedDescriptionKey: "không thấy người"]) }
        let m = CIImage(cvPixelBuffer: pb)
        let sx = CGFloat(cg.width) / m.extent.width, sy = CGFloat(cg.height) / m.extent.height
        return m.transformed(by: CGAffineTransform(scaleX: sx, y: sy))
    } else {
        let req = VNGenerateForegroundInstanceMaskRequest()
        try handler.perform([req])
        guard let obs = req.results?.first else { throw NSError(domain: "matte", code: 3, userInfo: [NSLocalizedDescriptionKey: "không thấy vật thể tiền cảnh"]) }
        let pb = try obs.generateScaledMaskForImage(forInstances: obs.allInstances, from: handler)
        return CIImage(cvPixelBuffer: pb)
    }
}

func writePNG(_ ci: CIImage, to url: URL, gray: Bool) throws {
    let cs = gray ? CGColorSpace(name: CGColorSpace.linearGray)! : CGColorSpace(name: CGColorSpace.sRGB)!
    let fmt: CIFormat = gray ? .L8 : .RGBA8
    guard let data = ctx.pngRepresentation(of: ci, format: fmt, colorSpace: cs, options: [:]) else { throw NSError(domain: "matte", code: 4, userInfo: [NSLocalizedDescriptionKey: "không ghi được PNG"]) }
    try data.write(to: url)
}

let a = CommandLine.arguments
func flag(_ n: String) -> String? { if let i = a.firstIndex(of: n), i + 1 < a.count { return a[i + 1] }; return nil }
guard a.count >= 4 else { print("Dùng: vision_matte image|frames <vào> <ra> [--mask-only] [--persons] [--fps N] [--scale S] [--start s] [--dur s]"); exit(2) }
let persons = a.contains("--persons")
do {
    if a[1] == "image" {
        guard let img = NSImage(contentsOfFile: a[2]), let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { print("không đọc được ảnh"); exit(1) }
        let mask = try maskImage(for: cg, persons: persons)
        if a.contains("--mask-only") { try writePNG(mask, to: URL(fileURLWithPath: a[3]), gray: true) }
        else {
            let src = CIImage(cgImage: cg)
            let out = src.applyingFilter("CIBlendWithMask", parameters: [kCIInputBackgroundImageKey: CIImage.empty(), kCIInputMaskImageKey: mask])
            try writePNG(out, to: URL(fileURLWithPath: a[3]), gray: false)
        }
        print("xong", a[3])
    } else if a[1] == "frames" {
        let asset = AVURLAsset(url: URL(fileURLWithPath: a[2]))
        guard let track = asset.tracks(withMediaType: .video).first else { print("không có track video"); exit(1) }
        let fps = Double(flag("--fps") ?? "30")!, scale = Double(flag("--scale") ?? "0.5")!
        let start = Double(flag("--start") ?? "0")!, durArg = flag("--dur").flatMap { Double($0) }
        let total = CMTimeGetSeconds(asset.duration)
        let dur = min(durArg ?? total, total - start)
        try FileManager.default.createDirectory(atPath: a[3], withIntermediateDirectories: true)
        let gen = AVAssetImageGenerator(asset: asset)
        gen.appliesPreferredTrackTransform = true
        gen.requestedTimeToleranceBefore = .zero; gen.requestedTimeToleranceAfter = .zero
        let nat = track.naturalSize.applying(track.preferredTransform)
        gen.maximumSize = CGSize(width: abs(nat.width) * scale, height: abs(nat.height) * scale)
        let n = Int(dur * fps)
        for i in 0..<n {
            let t = CMTime(seconds: start + Double(i) / fps, preferredTimescale: 6000)
            let cg = try gen.copyCGImage(at: t, actualTime: nil)
            let mask = try maskImage(for: cg, persons: persons)
            try writePNG(mask, to: URL(fileURLWithPath: String(format: "%@/m_%05d.png", a[3], i + 1)), gray: true)
            if i % 30 == 0 { FileHandle.standardError.write("khung \(i)/\(n)\n".data(using: .utf8)!) }
        }
        print("xong", n, "khung")
    }
} catch { print("lỗi:", error.localizedDescription); exit(1) }

// Đo biểu cảm khuôn mặt từng ảnh: độ mở mắt (EAR), độ mở miệng, độ cười. Dùng chọn khung thumbnail.
// Biên dịch: swiftc -O scripts/tools/face_metrics.swift -o scripts/bin/face_metrics
// Chạy: scripts/bin/face_metrics a.png b.png ...  -> mỗi dòng: tên<TAB>earL<TAB>earR<TAB>mouthOpen<TAB>smile<TAB>faceW<TAB>cx<TAB>cy
import Foundation
import Vision
import CoreImage

func box(_ pts: [CGPoint]) -> (w: CGFloat, h: CGFloat) {
    let xs = pts.map { $0.x }, ys = pts.map { $0.y }
    return (xs.max()! - xs.min()!, ys.max()! - ys.min()!)
}
for path in CommandLine.arguments.dropFirst() {
    guard let ci = CIImage(contentsOf: URL(fileURLWithPath: path)) else { continue }
    let req = VNDetectFaceLandmarksRequest()
    let h = VNImageRequestHandler(ciImage: ci, options: [:])
    try? h.perform([req])
    guard let f = req.results?.first, let lm = f.landmarks,
          let le = lm.leftEye, let re = lm.rightEye, let il = lm.innerLips, let ol = lm.outerLips else {
        print("\((path as NSString).lastPathComponent)\tNA"); continue
    }
    let bl = box(le.normalizedPoints), br = box(re.normalizedPoints), bi = box(il.normalizedPoints), bo = box(ol.normalizedPoints)
    let earL = bl.h / max(bl.w, 1e-6), earR = br.h / max(br.w, 1e-6)
    let mouthOpen = bi.h / max(bo.w, 1e-6)
    let o = ol.normalizedPoints
    let left = o.min(by: { $0.x < $1.x })!, right = o.max(by: { $0.x < $1.x })!
    let midY = o.map { $0.y }.reduce(0, +) / CGFloat(o.count)
    let smile = ((left.y + right.y) / 2 - midY) / max(bo.w, 1e-6)
    let bb = f.boundingBox
    print(String(format: "%@\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f", (path as NSString).lastPathComponent, earL, earR, mouthOpen, smile, bb.width, bb.midX, bb.midY))
}

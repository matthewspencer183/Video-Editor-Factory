#!/usr/bin/env python
"""Filter làm mịn da / đẹp mặt kiểu TikTok "Beauty" cho video người nói (chạy trên máy, miễn phí, không cần mạng).

Cách làm: Apple Vision (scripts/tools/face_landmarks.swift → scripts/bin/face_landmarks, tự biên dịch lần đầu) lấy điểm mốc mặt
→ dựng mặt nạ da (khuôn mặt + trán, TRỪ mắt/lông mày/môi, nhân thêm mặt nạ màu da để không dính tóc/râu/áo)
→ làm mịn tách tần số (bilateral giữ cạnh + trả lại một phần chi tiết để không "nhựa") + làm sáng/đều màu/ấm nhẹ + sáng mắt + bóng nhẹ.
Mặt nạ được làm mượt theo thời gian (EMA) để không rung; mất mặt vài khung thì giữ mặt nạ cũ rồi nhả dần.

Dùng:
  .venv/bin/python -I scripts/beauty_filter.py in.mp4 out.mp4 [--preset natural|tiktok|strong] [--smooth 0..1] [--bright 0..1]
        [--warm 0..1] [--eyes 0..1] [--glow 0..1] [--start s] [--dur s] [--compare] [--keep]
  --preset  natural (nhẹ, tự nhiên) | tiktok (mặc định, mịn rõ, sáng da) | strong (rất mịn, dễ thấy)
  --smooth/--bright/--warm/--eyes/--glow : ghi đè từng thông số của preset (0..1)
  --compare : xuất bản ghép Trước | Sau cạnh nhau để so sánh
  --keep    : giữ thư mục tạm (khung nhỏ + landmarks.json) để gỡ lỗi
Không có trong bản này: thu nhỏ mặt/ phóng mắt (cần biến dạng lưới, dễ méo nền) – chủ ý, vì video nói chuyện cần giữ mặt thật.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
import cv2

ROOT = Path(__file__).resolve().parent.parent
FF = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
FP = "/opt/homebrew/opt/ffmpeg-full/bin/ffprobe"
BIN = ROOT / "scripts" / "bin" / "face_landmarks"
SRC = ROOT / "scripts" / "tools" / "face_landmarks.swift"

PRESETS = {  # smooth, bright, warm, eyes, glow
    "natural": dict(smooth=0.45, bright=0.25, warm=0.15, eyes=0.20, glow=0.10),
    "tiktok": dict(smooth=0.75, bright=0.35, warm=0.25, eyes=0.35, glow=0.25),
    "strong": dict(smooth=1.00, bright=0.65, warm=0.30, eyes=0.45, glow=0.40),
}


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit(f"Lỗi: {' '.join(map(str, cmd[:3]))}…\n{r.stderr[-1200:]}")
    return r.stdout


def probe(src):
    o = json.loads(run([FP, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,nb_frames:stream_tags=rotate", "-of", "json", src]))["streams"][0]
    n, d = o["r_frame_rate"].split("/")
    return int(o["width"]), int(o["height"]), float(n) / float(d)


def poly(pts, W, H):
    return (np.array(pts, dtype=np.float64) * [W, H]).astype(np.int32)


def build_mask(face, W, H):
    """Mặt nạ da 0..1 (float32, HxW) từ landmarks Vision (toạ độ chuẩn hoá)."""
    r = face["regions"]
    x0, y0, bw, bh = face["bbox"]
    m = np.zeros((H, W), np.uint8)
    cont = np.array(r["faceContour"])
    if len(cont) < 5:
        return None
    brows = np.array(r["leftEyebrow"] + r["rightEyebrow"]) if r["leftEyebrow"] and r["rightEyebrow"] else None
    pts = [cont]
    if brows is not None:
        # trán: nâng lông mày lên ~28% chiều cao mặt, bó lại 90% bề ngang để tránh tóc mai
        up = brows.copy(); up[:, 1] -= 0.28 * bh
        cx = up[:, 0].mean(); up[:, 0] = cx + (up[:, 0] - cx) * 0.95
        pts += [up, brows]
    hull = cv2.convexHull(poly(np.vstack(pts), W, H))
    cv2.fillConvexPoly(m, hull, 255)
    k = max(3, int(bw * W * 0.012)) | 1
    # trừ mắt/ mày/ môi (nở nhẹ cho khỏi nhoè viền)
    for name, grow in (("leftEye", 1.9), ("rightEye", 1.9), ("leftEyebrow", 1.0), ("rightEyebrow", 1.0), ("outerLips", 1.15)):
        if r[name]:
            p = np.array(r[name]); c = p.mean(0); p = c + (p - c) * grow
            cv2.fillPoly(m, [poly(p, W, H)], 0)
    m = cv2.dilate(m, np.ones((3, 3), np.uint8))
    m = cv2.GaussianBlur(m, (0, 0), k * 1.4)
    return m.astype(np.float32) / 255.0


def skin_prob(bgr):
    ycc = cv2.cvtColor(bgr, cv2.COLOR_BGR2YCrCb).astype(np.float32)
    cr, cb = ycc[..., 1], ycc[..., 2]
    # elip da trong CrCb, mềm mép
    d = ((cr - 150) / 24.0) ** 2 + ((cb - 115) / 22.0) ** 2
    return np.clip(1.6 - d, 0, 1)


def beautify(img, mask, P):
    """img BGR uint8 (cả khung), mask float 0..1 cùng cỡ. Tính ở NỬA độ phân giải trong hộp bao mặt nạ, rồi cộng phần chênh lệch
    (đã phóng lại) vào khung gốc → nhanh ~4x, chi tiết mịn ở độ phân giải đầy đủ vẫn giữ."""
    ys, xs = np.where(mask[::4, ::4] > 0.02)
    if len(ys) == 0:
        return img
    pad = 8
    y1, y2 = max(0, ys.min() * 4 - pad), min(img.shape[0], ys.max() * 4 + 4 + pad)
    x1, x2 = max(0, xs.min() * 4 - pad), min(img.shape[1], xs.max() * 4 + 4 + pad)
    crop = img[y1:y2, x1:x2]
    ch, cw = crop.shape[:2]
    sz = (max(2, cw // 2), max(2, ch // 2))
    small = cv2.resize(crop, sz, interpolation=cv2.INTER_AREA)
    m = cv2.resize(mask[y1:y2, x1:x2], sz, interpolation=cv2.INTER_AREA)
    m = m * (0.35 + 0.65 * skin_prob(small))  # chỉ da, tránh tóc/râu
    f = small.astype(np.float32)
    s, h = P["smooth"], small.shape[1]
    sig_s = 12 + 22 * s
    base = cv2.bilateralFilter(small, 9, sig_s, 7)
    base = cv2.bilateralFilter(base, 9, sig_s * 0.8, 12).astype(np.float32)
    lowc = cv2.GaussianBlur(f, (0, 0), max(1.0, h * 0.004))
    keep = 0.30 - 0.15 * s  # trả lại chi tiết (lỗ chân lông mờ) để không nhựa
    sm = base + (f - lowc) * keep
    out = f + (sm - f) * (m[..., None] * min(1.0, 0.35 + 0.65 * s))
    lab = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
    L = lab[..., 0] / 255.0
    L2 = np.clip(L + P["bright"] * 0.10 * (1 - L) ** 0.8 * 2.2 * (L > 0.12), 0, 1)
    lab[..., 0] = (L + (L2 - L) * m) * 255.0
    lab[..., 2] += P["warm"] * 5.0 * m
    lab[..., 1] -= P["warm"] * 1.5 * m
    out = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
    if P["glow"] > 0:
        q = cv2.resize(out, (0, 0), fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        gl = cv2.resize(cv2.GaussianBlur(q, (0, 0), max(2.0, h * 0.02)), sz, interpolation=cv2.INTER_LINEAR)
        out = out + (np.maximum(gl - 150, 0) * P["glow"] * 0.6) * m[..., None]
    delta = cv2.resize(out - small.astype(np.float32), (cw, ch), interpolation=cv2.INTER_LINEAR)
    res = img.copy()
    res[y1:y2, x1:x2] = np.clip(crop.astype(np.float32) + delta, 0, 255).astype(np.uint8)
    return res


def eye_boost(img, face, W, H, amt):
    """Sáng + tương phản nhẹ lòng trắng/mống mắt (vùng quanh mắt), không đụng viền."""
    if amt <= 0:
        return img
    r = face["regions"]
    m = np.zeros((H, W), np.uint8)
    for n in ("leftEye", "rightEye"):
        if r[n]:
            p = np.array(r[n]); c = p.mean(0); p = c + (p - c) * 1.05
            cv2.fillPoly(m, [poly(p, W, H)], 255)
    if not m.any():
        return img
    m = cv2.GaussianBlur(m, (0, 0), max(1.5, W * 0.002)).astype(np.float32)[..., None] / 255.0
    f = img.astype(np.float32)
    boosted = np.clip((f - 128) * (1 + 0.18 * amt) + 128 + 10 * amt, 0, 255)
    return np.clip(f + (boosted - f) * m, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--preset", default="tiktok", choices=PRESETS)
    for k in ("smooth", "bright", "warm", "eyes", "glow"):
        ap.add_argument(f"--{k}", type=float)
    ap.add_argument("--start", type=float, default=0); ap.add_argument("--dur", type=float)
    ap.add_argument("--compare", action="store_true"); ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    P = dict(PRESETS[a.preset])
    for k in P:
        if getattr(a, k) is not None:
            P[k] = getattr(a, k)

    if not BIN.exists() or BIN.stat().st_mtime < SRC.stat().st_mtime:
        BIN.parent.mkdir(exist_ok=True)
        run(["swiftc", "-O", str(SRC), "-o", str(BIN)])
    W, H, fps = probe(a.src)
    tmp = Path(tempfile.mkdtemp(prefix="beauty_"))
    trim = ["-ss", str(a.start)] + (["-t", str(a.dur)] if a.dur else [])
    fr = tmp / "f"; fr.mkdir()
    dw = 540
    print(f"[1/3] khung nhỏ để dò mặt ({W}x{H} {fps:.2f}fps)…", file=sys.stderr)
    run([FF, "-v", "error", *trim, "-i", a.src, "-vf", f"scale={dw}:-2", "-q:v", "3", str(fr / "%06d.jpg")])
    nframes = len(list(fr.glob("*.jpg")))
    print(f"[2/3] dò điểm mốc ({nframes} khung)…", file=sys.stderr)
    run([str(BIN), str(fr), str(tmp / "lm.json")])
    lm = json.load(open(tmp / "lm.json"))["frames"]

    ow = W * 2 if a.compare else W
    rd = subprocess.Popen([FF, "-v", "error", *trim, "-i", a.src, "-vf", "scale=in_color_matrix=bt709:out_range=pc,format=bgr24", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    enc = [FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{ow}x{H}", "-r", f"{fps}", "-i", "-",
           *trim, "-i", a.src, "-map", "0:v", "-map", "1:a?",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
           "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", a.out]
    wr = subprocess.Popen(enc, stdin=subprocess.PIPE)
    print("[3/3] làm đẹp từng khung…", file=sys.stderr)
    ema = None; miss = 0; i = 0; fsz = W * H * 3
    while True:
        buf = rd.stdout.read(fsz)
        if len(buf) < fsz:
            break
        i += 1
        img = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
        faces = lm.get(f"{i:06d}.jpg", [])
        face = max(faces, key=lambda f: f["bbox"][2] * f["bbox"][3]) if faces else None
        if face:
            m = build_mask(face, W, H)
            if m is not None:
                ema = m if ema is None else 0.55 * m + 0.45 * ema
                miss = 0
                cur_face = face
            else:
                face = None
        if face is None and ema is not None:
            miss += 1
            ema = ema * (0.8 if miss > 3 else 1.0)
            if miss > 12:
                ema = None
        res = img
        if ema is not None:
            res = beautify(img, ema, P)
            if face:
                res = eye_boost(res, face, W, H, P["eyes"])
        if a.compare:
            res = np.hstack([img, res])
        wr.stdin.write(res.tobytes())
        if i % 60 == 0:
            print(f"  {i} khung", file=sys.stderr)
    wr.stdin.close(); wr.wait(); rd.wait()
    if a.keep:
        print("giữ thư mục tạm:", tmp, file=sys.stderr)
    else:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"xong {i} khung -> {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()

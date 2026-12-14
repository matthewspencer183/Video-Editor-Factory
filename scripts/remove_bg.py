#!/usr/bin/env python
"""Tách nền ảnh/ video bằng Apple Vision (chạy trên máy, miễn phí, không cần mạng/khóa; cần macOS 14+).

Lõi: scripts/tools/vision_matte.swift → scripts/bin/vision_matte (tự biên dịch lần đầu bằng swiftc).
  Ảnh :  .venv/bin/python -I scripts/remove_bg.py image in.jpg out.png [--persons] [--mask-only] [--bg "#1E90FF"]
  Video: .venv/bin/python -I scripts/remove_bg.py video in.mp4 out.webm [--persons] [--fps 30] [--scale 0.5] [--start 0] [--dur 5]
                                                                     [--feather 1.5] [--grow 0] [--format webm|mov|matte] [--bg "#00FF00"]
  --persons : chỉ giữ NGƯỜI (nhanh, hợp video người nói). Mặc định: người + vật thể tiền cảnh.
  --scale   : tỉ lệ khung đưa vào Vision (0.5 = nửa kích thước; nhanh hơn, mặt nạ được phóng lại đúng cỡ video).
  --feather : làm mềm mép mặt nạ (px, blur); --grow: nở(+)/co(−) mặt nạ vài px (bớt viền hào quang).
  --format  : webm = VP9 có alpha (yuva420p, nhẹ, Chrome/Remotion dùng được) | mov = ProRes 4444 có alpha (to, chất lượng cao) | matte = chỉ xuất mặt nạ xám .mp4.
  --bg      : thêm file xem thử <out>_preview.png/.mp4 ghép lên nền màu để kiểm tra mép.
Kết quả video luôn kèm <out>.matte.mp4 (mặt nạ xám) để dùng lại làm mask. Tốc độ ≈ 0.1–0.3 s/khung ở --scale 0.25–0.5.
Dùng trong Remotion: <OffthreadVideo src=... transparent /> (WebM VP9 alpha) – xem .claude/skills/agent-video/reference/background-removal.md.
"""
import argparse, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "scripts" / "bin" / "vision_matte"
SRC = ROOT / "scripts" / "tools" / "vision_matte.swift"
FF = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
FP = "/opt/homebrew/opt/ffmpeg-full/bin/ffprobe"


def ensure_bin():
    if BIN.exists() and BIN.stat().st_mtime >= SRC.stat().st_mtime:
        return
    BIN.parent.mkdir(exist_ok=True)
    print("Biên dịch vision_matte (lần đầu)…", flush=True)
    r = subprocess.run(["swiftc", "-O", str(SRC), "-o", str(BIN)], capture_output=True, text=True)
    if r.returncode:
        sys.exit("swiftc lỗi (cần Xcode Command Line Tools):\n" + r.stderr[-800:])


def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit(f"Lệnh lỗi: {' '.join(map(str, cmd))[:200]}\n{r.stderr[-800:]}")
    return r


def probe(path):
    out = sh([FP, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:stream_side_data=rotation", "-of", "default=nw=1", path]).stdout
    d = dict(l.split("=", 1) for l in out.splitlines() if "=" in l)
    w, h = int(d["width"]), int(d["height"])
    rot = int(float(d.get("rotation", "0")))
    if abs(rot) in (90, 270): w, h = h, w          # ffmpeg tự xoay theo metadata
    n, dnm = d["r_frame_rate"].split("/")
    return w, h, float(n) / float(dnm)


def cmd_image(a):
    ensure_bin()
    cmd = [str(BIN), "image", a.inp, a.out]
    if a.persons: cmd.append("--persons")
    if a.mask_only: cmd.append("--mask-only")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout + r.stderr)
    if a.bg and not a.mask_only:
        prev = os.path.splitext(a.out)[0] + "_preview.png"
        sh([FF, "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={a.bg.replace('#', '0x')}:s=16x16", "-i", a.out,
            "-filter_complex", "[0:v][1:v]scale2ref[bg][fg];[bg][fg]overlay=format=auto", "-frames:v", "1", prev])
        print("xem thử:", prev)
    print("Xong:", a.out)


def cmd_video(a):
    ensure_bin()
    w, h, vfps = probe(a.inp)
    fps = a.fps or vfps
    tmp = tempfile.mkdtemp(prefix="matte_")
    try:
        cmd = [str(BIN), "frames", a.inp, tmp, "--fps", str(fps), "--scale", str(a.scale), "--start", str(a.start)]
        if a.dur: cmd += ["--dur", str(a.dur)]
        if a.persons: cmd.append("--persons")
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in p.stdout: print("  " + line.rstrip(), flush=True)
        if p.wait(): sys.exit("vision_matte lỗi")
        # mặt nạ: phóng về đúng cỡ video, nở/co + làm mềm mép
        mf = f"scale={w}:{h}:flags=bicubic,format=gray"
        if a.grow > 0: mf += "," + ",".join(["dilation"] * int(round(a.grow)))
        elif a.grow < 0: mf += "," + ",".join(["erosion"] * int(round(-a.grow)))
        if a.feather > 0: mf += f",gblur=sigma={a.feather}"
        base = os.path.splitext(a.out)[0]
        matte = base + ".matte.mp4"
        sh([FF, "-y", "-loglevel", "error", "-framerate", str(fps), "-i", f"{tmp}/m_%05d.png", "-vf", mf + ",format=yuv420p", "-c:v", "libx264", "-crf", "12", "-preset", "fast", matte])
        if a.format == "matte":
            print("Xong (chỉ mặt nạ):", matte); return
        trim = ["-ss", str(a.start)] + (["-t", str(a.dur)] if a.dur else [])
        merge = f"[0:v]format=yuv420p[v];[1:v]format=gray[m];[v]format=rgba[c];[c][m]alphamerge[o]"
        if a.format == "webm":
            codec = ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", "24", "-b:v", "0", "-auto-alt-ref", "0", "-row-mt", "1"]
        else:
            codec = ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le"]
        sh([FF, "-y", "-loglevel", "error"] + trim + ["-i", a.inp, "-i", matte, "-filter_complex", merge, "-map", "[o]", "-an"] + codec + [a.out])
        if a.bg:
            prev = base + "_preview.mp4"
            col = a.bg.replace("#", "0x")
            sh([FF, "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={col}:s={w}x{h}:r={fps}", "-c:v", "libvpx-vp9", "-i", a.out,
                "-filter_complex", "[0:v][1:v]overlay=shortest=1,format=yuv420p", "-c:v", "libx264", "-crf", "20", prev])
            print("xem thử:", prev)
        print("Xong:", a.out, "+", matte)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    i = sp.add_parser("image"); i.set_defaults(fn=cmd_image)
    i.add_argument("inp"); i.add_argument("out"); i.add_argument("--persons", action="store_true"); i.add_argument("--mask-only", action="store_true"); i.add_argument("--bg")
    v = sp.add_parser("video"); v.set_defaults(fn=cmd_video)
    v.add_argument("inp"); v.add_argument("out")
    v.add_argument("--persons", action="store_true"); v.add_argument("--fps", type=float); v.add_argument("--scale", type=float, default=0.5)
    v.add_argument("--start", type=float, default=0.0); v.add_argument("--dur", type=float)
    v.add_argument("--feather", type=float, default=1.5); v.add_argument("--grow", type=float, default=0)
    v.add_argument("--format", choices=["webm", "mov", "matte"], default="webm"); v.add_argument("--bg")
    a = ap.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()

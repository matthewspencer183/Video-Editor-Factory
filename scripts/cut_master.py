#!/usr/bin/env python
"""Cắt clip thô thành bản master 9:16 (không đổi tốc độ giọng) + báo cáo mức âm thanh tại điểm cắt.

Hỗ trợ 2 góc máy (cfg.SRC2, OFFSET2, CROP2, GRADE2, CAM_PLAN) – nếu không có CAM_PLAN thì dựng 1 góc như cũ.
Chạy: VIDEO_DIR=Projects/<DựÁn>/<Series>/Videos/<video> .venv/bin/python -I scripts/cut_master.py
Vào: Raw/<cfg.SRC>; cấu hình cắt trong <video>/edit_config.py.  Ra (<video>/Work/):
  master_video.mp4  1440x2560 H.264 30fps, đã crop khung quanh gương mặt (zoom ~1.35x), keyframe mỗi 1s, KHÔNG tiếng
  master_voice.wav  48kHz mono, đã cắt + fade 10ms ở mỗi điểm cắt + chuẩn hóa ~-13 LUFS (không đổi tốc độ)
  cut_report.json   danh sách đoạn giữ, mốc cắt (raw → edit) và mức dBFS quanh mỗi điểm cắt
Tất cả mốc cắt nằm trên lưới 1/30s (khớp khung hình) và rơi vào khoảng lặng, không cắt giữa từ.
"""
import json, os, subprocess, sys, wave
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _video import RAW, W, cfg

FF = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
SRC = str(RAW / cfg.SRC)
SEGS, CROP = cfg.SEGS, cfg.CROP
FPS = 30


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-1500:])
    return r.stderr


def _video_single():
    vparts, vlabels = [], []
    for i, (a, b, _) in enumerate(SEGS):
        vparts.append(f"[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v{i}]")
        vlabels.append(f"[v{i}]")
    vf = ";".join(vparts) + ";" + "".join(vlabels) + (
        f"concat=n={len(SEGS)}:v=1:a=0,crop={CROP['w']}:{CROP['h']}:{CROP['x']}:{CROP['y']},"
        f"scale=1440:2560:flags=lanczos,fps={FPS},format=yuv420p[v]"
    )
    sh([FF, "-y", "-loglevel", "error", "-i", SRC, "-filter_complex", vf, "-map", "[v]",
        "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-g", str(FPS), "-an", "-movflags", "+faststart",
        W + "master_video.mp4"])


def video_multicam():
    """2 góc máy: cam1 (cfg.SRC) + cam2 (cfg.SRC2, lệch cfg.OFFSET2 s). Mỗi đoạn CAM_PLAN dựng riêng (tua nhanh -ss, chính xác khung),
    rồi nối copy. Số khung mỗi đoạn đúng bằng trục dựng; cam2 tone-map HLG→SDR (cfg.GRADE2) sau khi crop/scale cho nhanh."""
    import shutil
    pdir = W + "pieces/"
    shutil.rmtree(pdir, ignore_errors=True); os.makedirs(pdir)
    src2 = str(RAW / cfg.SRC2)
    vig = getattr(cfg, "CAM2_VIGNETTE", None)
    mask = None
    if vig:
        # Mặt nạ nhân (multiply) RGB: =1 quanh người, tối + ấm dần ra ngoài (tường/bàn của cam2 sáng/trắng hơn cam1)
        import cv2
        h, w = 2560, 1440
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        yn, xn = yy / h, xx / w

        def sstep(a, b, v):          # smoothstep, a→b có thể giảm dần
            t = np.clip((v - a) / (b - a), 0, 1)
            return t * t * (3 - 2 * t)

        hd = vig["head"]
        r_h = np.sqrt(((xn - hd["cx"]) / hd["rx"]) ** 2 + ((yn - hd["cy"]) / hd["ry"]) ** 2)
        t_wall = sstep(1.0, vig.get("head_r1", 1.5), r_h) * sstep(vig["wall_y1"], vig["wall_y0"], yn)          # tường phía trên vai, ngoài vùng đầu
        t_left = sstep(vig["left_x1"], vig["left_x0"], xn) * sstep(vig["desk_y0"], vig["wall_y1"], yn)  # dải tường bên trái
        t_desk = sstep(vig["desk_y0"], vig["desk_y1"], yn)                                    # mặt bàn phía dưới
        t = np.maximum(np.maximum(t_wall, t_left), t_desk)
        gain = np.array(vig["gain_rgb"], np.float32)[None, None, :]
        m = 1 - t[..., None] * (1 - gain)
        mask = W + "cam2_mask.png"
        cv2.imwrite(mask, np.clip(m[..., ::-1] * 255, 0, 255).astype(np.uint8))
    # trục dựng -> trục thô cam1: mỗi đoạn CAM_PLAN có thể cắt qua điểm nối SEGS
    edit_start, acc = [], 0
    for a, b, _ in SEGS:
        edit_start.append(acc); acc += b - a
    pieces = []
    for e0, e1, cam in cfg.CAM_PLAN:
        for k, (a, b, _) in enumerate(SEGS):
            s0, s1 = edit_start[k], edit_start[k] + (b - a)
            lo, hi = max(e0, s0), min(e1, s1)
            if hi > lo:
                pieces.append((a + (lo - s0), a + (hi - s0), cam))   # khung thô cam1 [ra, rb)
    assert sum(rb - ra for ra, rb, _ in pieces) == acc, "CAM_PLAN không phủ hết trục dựng"
    lst = []
    for i, (ra, rb, cam) in enumerate(pieces):
        n = rb - ra
        out = f"{pdir}p{i:03d}.mp4"
        if cam == 1:
            inp, t0, crop, grade = SRC, ra / FPS, CROP, ""
        else:
            inp, t0, crop, grade = src2, ra / FPS + cfg.OFFSET2, cfg.CROP2, "," + cfg.GRADE2
        base = f"crop={crop['w']}:{crop['h']}:{crop['x']}:{crop['y']},scale=1440:2560:flags=lanczos{grade}"
        enc = ["-frames:v", str(n), "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-g", str(FPS), "-keyint_min", str(FPS), "-an", out]
        if cam == 2 and mask:
            fc = (f"[0:v]{base},format=gbrp[a];[1:v]format=gbrp[m];[a][m]blend=all_mode=multiply:shortest=1,"
                  f"fps={FPS},tpad=stop_mode=clone:stop_duration=0.5,format=yuv420p[o]")
            sh([FF, "-y", "-loglevel", "error", "-ss", f"{t0:.6f}", "-i", inp, "-loop", "1", "-i", mask, "-filter_complex", fc, "-map", "[o]"] + enc)
        else:
            vf = f"{base},fps={FPS},tpad=stop_mode=clone:stop_duration=0.5,format=yuv420p"
            sh([FF, "-y", "-loglevel", "error", "-ss", f"{t0:.6f}", "-i", inp, "-vf", vf] + enc)
        lst.append(f"file '{out}'")
        print(f"  đoạn {i:2d}: cam{cam} khung thô {ra}-{rb} ({n} khung)", flush=True)
    open(pdir + "list.txt", "w").write("\n".join(lst) + "\n")
    sh([FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", pdir + "list.txt", "-c", "copy", "-movflags", "+faststart",
        W + "master_video.mp4"])


def main():
    # 1) VIDEO ----------------------------------------------------------------------------------
    if hasattr(cfg, "CAM_PLAN") and hasattr(cfg, "SRC2"):
        video_multicam()
    else:
        _video_single()

    # 2) AUDIO: cắt + fade 10ms ở đầu/cuối mỗi đoạn -------------------------------------------
    aparts, alabels = [], []
    for i, (a, b, _) in enumerate(SEGS):
        s, e = a / FPS, b / FPS
        d = e - s
        aparts.append(
            f"[0:a]atrim=start={s:.6f}:end={e:.6f},asetpts=PTS-STARTPTS,pan=mono|c0=0.5*c0+0.5*c1,"
            f"afade=t=in:st=0:d=0.010,afade=t=out:st={d-0.010:.6f}:d=0.010[a{i}]"
        )
        alabels.append(f"[a{i}]")
    af = ";".join(aparts) + ";" + "".join(alabels) + f"concat=n={len(SEGS)}:v=0:a=1[a]"
    sh([FF, "-y", "-loglevel", "error", "-i", SRC, "-filter_complex", af, "-map", "[a]", "-ar", "48000",
        "-c:a", "pcm_s16le", W + "voice_cut.wav"])

    # 3) CHUẨN HÓA ĐỘ LỚN (đo 2 lượt, gain tuyến tính + limiter, không nén động, không đổi tốc độ) ---
    out = sh([FF, "-hide_banner", "-i", W + "voice_cut.wav", "-af",
              "loudnorm=I=-13:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    j = json.loads(out[out.rindex("{"): out.rindex("}") + 1])
    ln = (f"loudnorm=I=-13:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    # alimiter: hạ đỉnh giọng về -5 dBFS (chỉ cắt các đỉnh ngắn) chừa chỗ cho nhạc + SFX khi trộn trong Remotion
    sh([FF, "-y", "-loglevel", "error", "-i", W + "voice_cut.wav", "-af", ln + ",alimiter=limit=0.56:attack=3:release=50:level=disabled,pan=stereo|c0=c0|c1=c0",
        "-ar", "48000", "-c:a", "pcm_s16le", W + "master_voice.wav"])

    # 4) BÁO CÁO ĐIỂM CẮT theo mức âm thanh (trên bản GỐC, ±5ms quanh điểm cắt) -----------------
    w = wave.open(W + "raw48k.wav")
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768

    def lvl(t, half=0.005):
        seg = x[max(int((t - half) * sr), 0): int((t + half) * sr)]
        return round(float(20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)), 1)

    rep, edit_t = [], 0.0
    for i, (a, b, why) in enumerate(SEGS):
        s, e = a / FPS, b / FPS
        rep.append(dict(seg=i + 1, raw_in=round(s, 3), raw_out=round(e, 3), edit_in=round(edit_t, 3),
                        edit_out=round(edit_t + (e - s), 3), level_in_dbfs=lvl(s), level_out_dbfs=lvl(e), why=why))
        edit_t += e - s
    json.dump(dict(segments=rep, total_s=round(edit_t, 3), frames=int(round(edit_t * FPS)), loudnorm_measured=j),
              open(W + "cut_report.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    print("tổng", round(edit_t, 3), "s")


if __name__ == "__main__":
    main()

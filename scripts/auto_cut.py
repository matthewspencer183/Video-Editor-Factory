#!/usr/bin/env python
"""Cắt ậm ừ + khoảng lặng thừa + tăng tốc (mặc định 1.2x) cho clip người nói. Dùng cho Personal-Branding (mọi video).

Chạy:  VIDEO_DIR=Projects/<DựÁn>/<Series>/Videos/<slug> .venv/bin/python -I scripts/auto_cut.py <raw.mov> [--words Work/words_large.json]
          [--voice Work/demucs/htdemucs/audio44/vocals.wav] [--speed 1.2] [--max-gap 0.32] [--keep-gap 0.12] [--pad 0.05]
          [--plan-only] [--size 1080x1920]
Vào : words_large.json (transcribe_probs.py) – từng từ có mốc s/e (+ xác suất p).
Ra (<video>/Work/):
  cut_plan.json    danh sách đoạn GIỮ theo mốc raw [[s,e],...], các từ bị bỏ (ậm ừ), tổng thời lượng trước/sau, tốc độ
  words_cut.json   các từ còn lại với mốc đã quy về timeline SAU cắt + tăng tốc (dùng làm sub/ broll)
  master_cut.mp4   1080x1920 H.264 30fps, đã cắt + 1.2x (video), tiếng: voice (demucs vocals nếu có, không thì tiếng gốc) đã atempo 1.2 (giữ cao độ)
Cắt:
  - Bỏ từ ậm ừ (ừ, ừm, à, ờ, ơ, ậm, ạ ờ, hm, hừm, ờm, uh, um, ê…) và cụm lặp liền nhau (nói vấp "mình mình", "là là").
  - Khoảng lặng giữa 2 từ > --max-gap (0.32 s) rút còn --keep-gap (0.12 s); điểm cắt đệm --pad quanh từ và co về chỗ năng lượng thấp nhất.
  - Mọi mốc cắt nằm trên lưới khung 1/30 s.
"""
import argparse, json, os, subprocess, sys, wave
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _video import W

FF = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
FPS = 30
FILLERS = {"ừ", "ừm", "ừ ừ", "à", "ờ", "ờm", "ơ", "ậm", "hm", "hừm", "hừ", "ưm", "ừ.", "ờ.", "ừm.", "à.", "uh", "um", "ê", "ạ", "ơ.", "hmm", "ớ"}


def norm(w):
    return w.strip().lower().strip(".,!?;:…\"'()")


def load_words(p):
    d = json.load(open(p))
    ws = d["words"] if isinstance(d, dict) else d
    out = []
    for w in ws:
        t = w.get("w", w.get("word", "")).strip()
        s, e = w.get("s", w.get("start")), w.get("e", w.get("end"))
        out.append(dict(w=t, s=float(s), e=float(e), p=w.get("p", w.get("prob"))))
    return out


def energy_track(wav_path, hop=0.01):
    with wave.open(wav_path) as f:
        sr, n, ch = f.getframerate(), f.getnframes(), f.getnchannels()
        a = np.frombuffer(f.readframes(n), dtype=np.int16).astype(np.float32)
    if ch > 1:
        a = a.reshape(-1, ch).mean(1)
    h = int(sr * hop)
    m = len(a) // h
    return np.sqrt((a[: m * h].reshape(m, h) ** 2).mean(1)) + 1e-6, hop


def snap_quiet(t, en, hop, win=0.06):
    """Dịch mốc t về điểm năng lượng thấp nhất trong ±win giây."""
    i0, i1 = max(0, int((t - win) / hop)), min(len(en) - 1, int((t + win) / hop))
    if i1 <= i0:
        return t
    return (i0 + int(np.argmin(en[i0:i1 + 1]))) * hop


def grid(t):
    return round(t * FPS) / FPS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("--words", default=None)
    ap.add_argument("--voice", default=None, help="wav giọng đã tách (demucs vocals); mặc định dùng tiếng gốc của raw")
    ap.add_argument("--speed", type=float, default=1.2)
    ap.add_argument("--max-gap", type=float, default=0.22)
    ap.add_argument("--min-sil", type=float, default=0.22)
    ap.add_argument("--sil-thr", type=float, default=0.10, help="ngưỡng lặng = tỉ lệ so với mức giọng trung vị")
    ap.add_argument("--keep-gap", type=float, default=0.12)
    ap.add_argument("--pad", type=float, default=0.05)
    ap.add_argument("--plan-only", action="store_true")
    ap.add_argument("--size", default="1080x1920")
    a = ap.parse_args()

    words = load_words(a.words or W + "words_large.json")
    en = hop = None
    if a.voice:
        en, hop = energy_track(a.voice or sys.exit('Cần --voice'))

    # 1) bỏ ậm ừ + lặp
    kept, dropped = [], []
    for w in words:
        n = norm(w["w"])
        if n in FILLERS or n == "":
            dropped.append(w); continue
        if kept and norm(kept[-1]["w"]) == n and w["s"] - kept[-1]["e"] < 0.5 and len(n) <= 4:
            dropped.append(kept.pop()); kept.append(w); continue  # "mình mình" → giữ từ sau
        kept.append(w)

    # 2) vùng có tiếng theo NĂNG LƯỢNG giọng (mốc từ của Whisper hay lệch muộn 0.2-0.3 s sau khoảng lặng → không dùng làm mặt nạ)
    hop = hop or 0.01
    if en is None:
        sys.exit("Cần --voice (wav giọng đã tách) để cắt theo năng lượng.")
    m = len(en)
    spk = float(np.median([en[int(w["s"] / hop):int(w["e"] / hop) + 1].mean() for w in kept if w["e"] - w["s"] > 0.1 and int(w["e"] / hop) < m]))
    thr = spk * a.sil_thr
    sm = np.convolve(en, np.ones(3) / 3, mode="same")
    voiced = sm >= thr
    # đóng khe lặng ngắn hơn min_sil (nhịp tự nhiên giữa từ)
    ms = int(a.min_sil / hop)
    i = 0
    while i < m:
        if not voiced[i]:
            j = i
            while j < m and not voiced[j]:
                j += 1
            if i > 0 and j < m and (j - i) < ms:
                voiced[i:j] = True
            i = j
        else:
            i += 1
    chunks, i = [], 0
    while i < m:
        if voiced[i]:
            j = i
            while j < m and voiced[j]:
                j += 1
            chunks.append([i * hop, j * hop]); i = j
        else:
            i += 1
    # chunk không có từ nào ở gần (±0.4 s trước / 0.2 s sau) và ngắn → ngân/ậm ừ/tiếng thở: bỏ
    mids = np.array([(w["s"] + w["e"]) / 2 for w in kept])
    segs, dropped_chunks = [], []
    for s0, e0 in chunks:
        has = bool(np.any((mids >= s0 - 0.4) & (mids <= e0 + 0.2)))
        if not has and e0 - s0 <= 1.5:
            if e0 - s0 >= 0.15:
                dropped_chunks.append(dict(w="(ngân/ậm ừ)", s=s0, e=e0, p=None))
            continue
        if e0 - s0 < 0.12:
            continue
        s1, e1 = snap_quiet(s0 - a.pad, en, hop, 0.04), snap_quiet(e0 + a.pad, en, hop, 0.04)
        s1, e1 = max(0.0, grid(s1)), grid(e1)
        if segs and s1 <= segs[-1][1] + 1 / FPS:
            segs[-1][1] = max(segs[-1][1], e1)
        else:
            segs.append([s1, e1])
    dropped += dropped_chunks
    dur_in = sum(e - s for s, e in segs)
    dur_out = dur_in / a.speed

    # 3) mốc mới của từng từ (sau cắt + tăng tốc): gán từ vào đoạn gần nhất rồi ép tuần tự
    cum, starts = 0.0, []
    for s, e in segs:
        starts.append(cum); cum += e - s
    wc, last_end = [], 0.0
    for w in kept:
        mid = (w["s"] + w["e"]) / 2
        k = min(range(len(segs)), key=lambda q: 0 if segs[q][0] <= mid <= segs[q][1] else min(abs(mid - segs[q][0]), abs(mid - segs[q][1])))
        s, e = segs[k]
        ws_, we_ = min(max(w["s"], s), e), min(max(w["e"], s), e)
        t0, t1 = (starts[k] + ws_ - s) / a.speed, (starts[k] + we_ - s) / a.speed
        t0 = max(t0, last_end)
        t1 = max(t1, t0 + 0.06)
        last_end = t1
        wc.append(dict(w=w["w"], s=round(t0, 3), e=round(t1, 3), p=w["p"], raw_s=w["s"]))
    json.dump(dict(speed=a.speed, segments=segs, dur_before=words[-1]["e"] if words else 0, dur_kept=dur_in, dur_after=dur_out,
                   dropped=[dict(w=d["w"], s=d["s"], e=d["e"]) for d in dropped]), open(W + "cut_plan.json", "w"), ensure_ascii=False, indent=1)
    json.dump(wc, open(W + "words_cut.json", "w"), ensure_ascii=False, indent=1)
    print(f"{len(segs)} đoạn giữ · {len(dropped)} ngân/ậm ừ/lặp bỏ · giữ {dur_in:.1f}s → sau {a.speed}x = {dur_out:.1f}s · words_cut.json {len(wc)} từ")
    if a.plan_only:
        return

    # 4) dựng master_cut.mp4
    wd, ht = a.size.split("x")
    vparts, aparts = [], []
    for i, (s, e) in enumerate(segs):
        vparts.append(f"[0:v]trim=start={s:.4f}:end={e:.4f},setpts=PTS-STARTPTS[v{i}]")
        aparts.append(f"[1:a]atrim=start={s:.4f}:end={e:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.008,afade=t=out:st={max(0, e - s - 0.008):.4f}:d=0.008[a{i}]")
    n = len(segs)
    fc = ";".join(vparts + aparts) + ";" + "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,setpts=PTS/{a.speed},scale={wd}:{ht}:flags=lanczos,fps={FPS},format=yuv420p[v];" + \
        "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1,atempo={a.speed},aresample=48000[a]"
    open(W + "cut_filter.txt", "w").write(fc)
    cmd = [FF, "-y", "-loglevel", "error", "-i", a.raw, "-i", a.voice or a.raw, "-/filter_complex", W + "cut_filter.txt",
           "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-g", str(FPS), "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", W + "master_cut.mp4"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-1500:])
    print("xong", W + "master_cut.mp4")


if __name__ == "__main__":
    main()

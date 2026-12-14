#!/usr/bin/env python
"""Kiểm từng khối "ờ" (Work/fillers.json) bằng Whisper: bỏ khối khỏi âm thanh, phiên âm lại cửa sổ ±1.5s; nếu chữ KHÔNG đổi → là tiếng đệm → cắt.
Ghi SEGS mới vào edit_config.py (bản gốc: edit_config.py.pre_filler). Chạy: VIDEO_DIR=<video> .venv/bin/python -I scripts/filler_cut.py [--apply]"""
import json, os, re, shutil, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _video import VIDEO, W, cfg
from faster_whisper import WhisperModel
sr = 16000
x = np.frombuffer(wave.open(W + "raw16k.wav").readframes(10**9), dtype=np.int16).astype(np.float32) / 32768
m = WhisperModel("large-v3", device="cpu", compute_type="int8")
def asr(a):
    segs, _ = m.transcribe(a, language="vi", beam_size=5, condition_on_previous_text=False, vad_filter=False, temperature=0.0)
    t = " ".join(s.text for s in segs).lower()
    return re.sub(r"[^\w\s]", "", t).split()
segs = [(a / 30, b / 30) for a, b, _ in cfg.SEGS]
blocks = json.load(open(W + "fillers.json"))
cuts, report = [], []
for b in blocks:
    dur = b["e"] - b["s"]
    if dur < 0.20: continue
    s0, e0 = b["s"] - 0.04, b["e"] + 0.06
    if not any(s0 < sb and e0 > sa for sa, sb in segs): continue   # ngoài đoạn giữ
    w0, w1 = max(0, s0 - 1.5), min(len(x) / sr, e0 + 1.5)
    a = x[int(w0 * sr):int(w1 * sr)]
    o = asr(a)
    opts = [("CẮT", s0, e0)]
    opts.append(("RÚT", s0 + 0.14, e0))      # ngân: giữ ~0.10s đầu, bỏ phần ngân
    done = False
    for tag, cs, ce in opts:
        i, j = int((cs - w0) * sr), int((ce - w0) * sr)
        fade = 160
        c = np.concatenate([a[:i], a[j:]]).copy()
        c[max(0, i - fade):i] *= np.linspace(1, 0, min(fade, i)); c[i:i + fade] *= np.linspace(0, 1, min(fade, len(c) - i))
        n = asr(c)
        if o[1:-1] == n[1:-1]:
            cuts.append((cs, ce)); report.append((round(b["s"], 2), round(b["e"], 2), tag, " ".join(o[1:-1])[:60])); done = True; break
    if not done: report.append((round(b["s"], 2), round(b["e"], 2), "GIỮ", " ".join(o[1:-1])[:60]))
for r in report: print(*r)
if "--apply" in sys.argv:
    out = []
    for a, b, why in cfg.SEGS:
        pieces = [(a / 30, b / 30)]
        for cs, ce in cuts:
            nxt = []
            for p0, p1 in pieces:
                if ce <= p0 or cs >= p1: nxt.append((p0, p1)); continue
                if cs > p0: nxt.append((p0, cs))
                if ce < p1: nxt.append((ce, p1))
            pieces = nxt
        for p0, p1 in pieces:
            fa, fb = round(p0 * 30), round(p1 * 30)
            if fb - fa >= 3: out.append((fa, fb, why))
    cp = str(VIDEO / "edit_config.py")
    if not os.path.exists(cp + ".pre_filler"): shutil.copy(cp, cp + ".pre_filler")
    src = open(cp + ".pre_filler").read()
    k0 = src.index("SEGS = ["); k1 = src.index("\n]\n", k0) + 3
    new = "SEGS = [\n" + "\n".join(f"    ({a}, {b}, {r!r})," for a, b, r in out) + "\n]\n"
    open(cp, "w").write(src[:k0] + new + src[k1:])
    print("ghi SEGS", len(cfg.SEGS), "→", len(out), "| cắt", len(cuts), "khối", round(sum(e - s for s, e in cuts), 2), "s")

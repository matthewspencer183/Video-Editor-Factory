#!/usr/bin/env python
"""Làm mềm bản cắt giọng (đỡ "gắt"): (A) điểm cắt đang rơi giữa tiếng nói → lùi/tiến tới khung lặng gần nhất (≤6 khung) để không cụt đầu/đuôi từ;
(B) khoảng nghỉ giữa hai đoạn giữ lại tối đa 9 khung (0.3s) nếu phần đó thật sự LẶNG (không đụng khối "ờ" đã cắt, vì đó có tiếng).
Chạy: VIDEO_DIR=<video> .venv/bin/python -I scripts/soften_cuts.py [--apply]   (bản gốc: edit_config.py.pre_soften)"""
import os, shutil, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _video import VIDEO, W, cfg
w = wave.open(W + "raw16k.wav"); sr = w.getframerate()
x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
n = len(x) * 30 // sr
spf = sr / 30
db = np.array([20 * np.log10(np.sqrt(np.mean(x[int(f * spf):int((f + 1) * spf)] ** 2)) + 1e-9) for f in range(n)])
floor = np.percentile(db, 15)
quiet = lambda f: 0 <= f < n and db[f] < floor + 7
loud = lambda f: 0 <= f < n and db[f] > floor + 18
segs = [list(s) for s in cfg.SEGS]
chg = 0
for s in segs:                                   # A: cắt giữa tiếng nói
    a, b = s[0], s[1]
    if loud(a) or loud(a - 1):
        for k in range(1, 7):
            if quiet(a - k): s[0] = a - k; chg += 1; break
    if loud(b - 1) or loud(b):
        for k in range(1, 7):
            if quiet(b + k - 1): s[1] = b + k; chg += 1; break
for p, q in zip(segs, segs[1:]):                 # B: trả lại nhịp nghỉ
    g = q[0] - p[1]
    if g <= 0: continue
    keep = min(g, 9); ea = int(np.ceil(keep * 0.55)); eb = keep - ea
    i = 0
    while i < ea and quiet(p[1] + i): i += 1
    p[1] += i; chg += i > 0
    j = 0
    while j < eb and quiet(q[0] - 1 - j): j += 1
    q[0] -= j; chg += j > 0
tot0 = sum(b - a for a, b, _ in cfg.SEGS); tot1 = sum(b - a for a, b, _ in segs)
print(f"{VIDEO.name}: {len(segs)} đoạn, {chg} điểm chỉnh, +{(tot1-tot0)/30:.2f}s ({tot0/30:.1f}→{tot1/30:.1f}s)")
if "--apply" in sys.argv:
    cp = str(VIDEO / "edit_config.py")
    if not os.path.exists(cp + ".pre_soften"): shutil.copy(cp, cp + ".pre_soften")
    src = open(cp + ".pre_soften").read()
    k0 = src.index("SEGS = ["); k1 = src.index("\n]\n", k0) + 3
    new = "SEGS = [\n" + "\n".join(f"    ({a}, {b}, {r!r})," for a, b, r in segs) + "\n]\n"
    open(cp, "w").write(src[:k0] + new + src[k1:])

#!/usr/bin/env python
"""Dò tiếng đệm "ờ/ừm" (nguyên âm ngân, phẳng) bằng formant LPC trên Work/raw16k.wav.
Chạy: VIDEO_DIR=<video> .venv/bin/python -I scripts/filler_detect.py [t0 t1]  → in các khối (s, e, dB) và ghi Work/fillers.json.
Khối = ≥0.20s liên tục: có hơi (>-42 dB), F1 450–950, F2 900–2000 Hz, F1/F2 ổn định (đổi <9% so với trung vị khối)."""
import json, os, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _video import W
w = wave.open(W + "raw16k.wav"); sr = 16000
x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
t0 = float(sys.argv[1]) if len(sys.argv) > 2 else 0.0
t1 = float(sys.argv[2]) if len(sys.argv) > 2 else len(x) / sr
N, H, ORD = 400, 160, 14
pre = np.append(x[0], x[1:] - 0.97 * x[:-1])
win = np.hamming(N)
def formants(fr):
    fr = fr * win
    r = np.correlate(fr, fr, "full")[N - 1:N + ORD]
    if r[0] < 1e-6: return None
    R = np.array([[r[abs(i - j)] for j in range(ORD)] for i in range(ORD)]) + 1e-6 * r[0] * np.eye(ORD)
    try: a = np.linalg.solve(R, r[1:ORD + 1])
    except Exception: return None
    roots = np.roots(np.concatenate([[1], -a]))
    roots = roots[np.imag(roots) > 0.01]
    ang = np.angle(roots) * sr / (2 * np.pi); bw = -np.log(np.abs(roots)) * sr / np.pi
    f = sorted(ang[(ang > 150) & (ang < 3800) & (bw < 350)])
    return f[:2] if len(f) >= 2 else None
fr_n = int((t1 - t0) * sr)
i0 = int(t0 * sr)
rows = []
for k in range((fr_n - N) // H):
    s = i0 + k * H
    seg = pre[s:s + N]; raw = x[s:s + N]
    db = 20 * np.log10(np.sqrt((raw ** 2).mean()) + 1e-9)
    f = formants(seg) if db > -48 else None
    sp = np.abs(np.fft.rfft(raw * win)); fr = np.fft.rfftfreq(N, 1 / sr)
    cen = float((sp * fr).sum() / (sp.sum() + 1e-9)) if db > -48 else 9999
    rows.append((t0 + k * 0.01, db, f, cen))
ok = []
for t, db, f, cen in rows:
    ok.append(bool(f and 380 <= f[0] <= 1000 and 800 <= f[1] <= 2400) or (cen < 700 and db > -40))
# gom khối, cho phép lỗ 1 khung
blocks, i, n = [], 0, len(rows)
while i < n:
    if ok[i]:
        j = i
        while j + 2 < n and (ok[j + 1] or ok[j + 2]): j += 1
        blocks.append((i, j)); i = j + 1
    else: i += 1
out = []
for a, b in blocks:
    if (b - a + 1) < 14: continue
    fs = np.array([rows[k][2] for k in range(a, b + 1) if rows[k][2]])
    if len(fs) < 4: fs = np.array([[300, 1000]] * 6)
    m1, m2 = np.median(fs[:, 0]), np.median(fs[:, 1])
    st = np.mean((np.abs(fs[:, 0] - m1) / m1 < 0.14) & (np.abs(fs[:, 1] - m2) / m2 < 0.14))
    dbs = np.array([rows[k][1] for k in range(a, b + 1)])
    if st < 0.65: continue
    out.append({"s": round(rows[a][0], 2), "e": round(rows[b][0] + 0.025, 2), "f1": int(m1), "f2": int(m2), "db": int(dbs.mean()), "stab": round(float(st), 2)})
for o in out: print(o)
json.dump(out, open(W + "fillers.json", "w"), ensure_ascii=False, indent=1)

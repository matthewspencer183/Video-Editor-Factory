#!/usr/bin/env python
"""Nhạc nền "piano + soft synth" tổng hợp bằng numpy (không dùng mẫu thu sẵn) -> public/music/piano_soft.wav

  C maj7 – Am7 – F maj7 – G, 78 BPM, 4/4: piano arpeggio móc đơn (thưa, nhẹ, có hơi nhấc phím), bass đàn thấp,
  pad synth mềm (saw dải hạn chế, lệch 3 giọng, vào chậm), vang (reverb tổng hợp) ~2s, lọc cao tần êm.
  Chuẩn hóa -26 LUFS tích hợp (Remotion hạ tiếp bằng `volume` để nằm dưới giọng). 43.6s, fade vào 1s / ra 0.8s (đuôi giữ mức để thẻ cuối ≈ −28 dBFS như video mẫu).
Chạy: .venv/bin/python -I scripts/make_music.py
"""
import os, json, subprocess, wave
import numpy as np

SR = 48000
BPM = 78
BEAT = 60 / BPM
BAR = 4 * BEAT
DUR = 43.6
N = int(DUR * SR)
rng = np.random.default_rng(11)
L = np.zeros(N + SR * 4); R = np.zeros(N + SR * 4)


def hz(m): return 440.0 * 2 ** ((m - 69) / 12)


def add(buf_l, buf_r, x, start, pan):
    i = int(start * SR)
    if i >= N or i < 0: return
    j = min(i + len(x), len(L))
    x = x[: j - i]
    gl, gr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf_l[i:j] += x * gl; buf_r[i:j] += x * gr


def piano(m, vel, dur=3.4):
    f0 = hz(m); n = int(dur * SR); t = np.arange(n) / SR
    out = np.zeros(n)
    T0 = min(3.6, 3.0 * (220 / f0) ** 0.30 + 0.4)
    for strg in (-0.6, 0.6):                         # 2 dây lệch nhẹ -> hơi "sống"
        for k in range(1, 15):
            fk = f0 * k * np.sqrt(1 + 0.0004 * k * k) * 2 ** (strg / 1200)
            if fk > 9000: break
            amp = (1.0 / k ** 1.05) * (vel ** (0.12 * (k - 1)))
            tau = T0 / (1 + 0.55 * (k - 1))
            out += amp * np.sin(2 * np.pi * fk * t + rng.uniform(0, 6.28)) * np.exp(-t / tau)
    att = np.minimum(t / 0.004, 1.0)
    rel = np.clip((dur - t) / 0.25, 0, 1)
    ham = rng.standard_normal(n) * np.exp(-t / 0.012) * 0.02 * vel          # tiếng búa rất nhẹ
    return (out * att * rel + ham) * vel * 0.16


def pad(midis, dur, att=0.7, rel=1.1):
    n = int(dur * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for m in midis:
        for cents in (-7, 0, 7):
            f = hz(m) * 2 ** (cents / 1200)
            for k in range(1, 9):
                if f * k > 4500: break
                out += (1.0 / k ** 1.7) * np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6.28))
    env = np.minimum(t / att, 1.0) * np.clip((dur - t) / rel, 0, 1)
    return out * env * 0.020 / max(len(midis), 1) ** 0.5


def bass(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = hz(m)
    x = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t)
    return x * np.minimum(t / 0.03, 1) * np.exp(-t / 2.4) * np.clip((dur - t) / 0.4, 0, 1) * 0.10


CH = [  # (bass, arp 4 nốt, pad)
    (36, [55, 59, 64, 67], [48, 55, 59, 64]),   # Cmaj7
    (45, [57, 60, 64, 67], [45, 52, 60, 64]),   # Am7
    (41, [57, 60, 64, 65], [41, 48, 57, 64]),   # Fmaj7
    (43, [55, 59, 62, 67], [43, 50, 59, 62]),   # G
]
PAT = [0, 1, 2, 3, 2, 1, 2, 1]
VEL = [0.80, 0.52, 0.62, 0.56, 0.66, 0.50, 0.58, 0.48]
bars = int(np.ceil(DUR / BAR))
for b in range(bars):
    c = CH[b % 4]; t0 = b * BAR
    add(L, R, pad(c[2], BAR + 1.3), t0 - 0.05, 0.0)
    add(L, R, bass(c[0], BAR + 0.3), t0, 0.0)
    for k in range(8):
        if b % 4 == 3 and k in (5, 7) and rng.random() < 0.7: continue          # chừa hơi thở cuối vòng
        if rng.random() < 0.06: continue
        tt = t0 + k * BEAT / 2 + rng.uniform(-0.008, 0.008)
        m = c[1][PAT[k]]
        add(L, R, piano(m, VEL[k] * rng.uniform(0.9, 1.05)), tt, pan=(m - 60) / 28)

# Vang: IR tổng hợp ~2.1s, hai kênh khác nhau, tắt dần + cắt cao tần
def make_ir(seed):
    r = np.random.default_rng(seed); n = int(2.1 * SR); t = np.arange(n) / SR
    ir = r.standard_normal(n) * np.exp(-t / 0.55)
    ir = np.convolve(ir, np.ones(6) / 6, mode="same")
    for d, g in ((0.021, 0.5), (0.037, 0.35), (0.061, 0.25)):
        ir[int(d * SR)] += g * 3
    return ir / np.sqrt(np.sum(ir ** 2))


def conv(x, ir):
    nfft = 1 << int(np.ceil(np.log2(len(x) + len(ir))))
    return np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[: len(x)]


wl = conv(L, make_ir(1)); wr = conv(R, make_ir(2))
Lm = L + 0.55 * wl; Rm = R + 0.55 * wr
# lọc êm cao tần (trên ~6kHz) bằng FFT
def lp(x, fc=6000):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= 1 / (1 + (f / fc) ** 4); return np.fft.irfft(X, len(x))
Lm, Rm = lp(Lm), lp(Rm)
Lm, Rm = Lm[:N], Rm[:N]
t = np.arange(N) / SR
fade = np.minimum(t / 1.0, 1) * np.clip((DUR - t) / 0.8, 0, 1)   # tắt dần chính do Remotion `volume` làm; file chỉ êm 0.8s cuối
Lm *= fade; Rm *= fade
peak = max(np.abs(Lm).max(), np.abs(Rm).max()); Lm, Rm = Lm / peak * 0.7, Rm / peak * 0.7

import tempfile
tmp = os.path.join(tempfile.mkdtemp(), "music_raw.wav")
with wave.open(tmp, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.stack([Lm, Rm], 1) * 32767).astype(np.int16).tobytes())

FF = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
r = subprocess.run([FF, "-hide_banner", "-i", tmp, "-af", "loudnorm=I=-26:TP=-3:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
j = json.loads(r[r.rindex("{"): r.rindex("}") + 1])
ln = (f"loudnorm=I=-26:TP=-3:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
      f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
subprocess.run([FF, "-y", "-loglevel", "error", "-i", tmp, "-af", ln, "-ar", str(SR), "-c:a", "pcm_s16le", "public/music/piano_soft.wav"], check=True)
print("ok public/music/piano_soft.wav", round(DUR, 1), "s; đo trước chuẩn hóa", j["input_i"], "LUFS")

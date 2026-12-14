#!/usr/bin/env python
"""Tạo 3 tiếng hiệu ứng nhỏ bằng tổng hợp (numpy) -> public/sfx/*.wav, 48kHz mono 16-bit.

LƯU Ý: phân tích 3 video mẫu KHÔNG phát hiện tiếng click/pop lặp theo phụ đề (xem style-spec.md mục 8),
nên đây là tiếng "tick" kín đáo do tôi thiết kế theo yêu cầu; chỉnh/đổi file trong public/sfx nếu muốn tiếng khác.
  click.wav  ~25ms  – mỗi cụm phụ đề xuất hiện (tick khô, đỉnh file -6 dBFS; Remotion đặt volume 0.5 -> đỉnh ~-12 dBFS)
  pop.wav    ~120ms – popup đồ họa hiện (nốt trầm quét lên nhẹ)
  swish.wav  ~450ms – đồ họa phủ hết vào/ra (gió quét lọc băng thông)
"""
import wave, numpy as np
SR = 48000
rng = np.random.default_rng(7)


def save(name, x, peak_db=-10.0):
    x = x / (np.abs(x).max() + 1e-9) * 10 ** (peak_db / 20)
    with wave.open(f"public/sfx/{name}.wav", "wb") as w:
        # STEREO (dual-mono): Remotion hạ file mono 3 dB khi trải ra 2 loa, làm lệch mức so với nhạc stereo
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.stack([x, x], 1) * 32767).astype(np.int16).tobytes())


def env(n, attack, decay_tau):
    t = np.arange(n) / SR
    return np.minimum(t / attack, 1.0) * np.exp(-t / decay_tau)


# click: nhiễu băng 2–6kHz rất ngắn + thân 1.8kHz tắt nhanh
n = int(0.025 * SR); t = np.arange(n) / SR
noise = rng.standard_normal(n)
spec = np.fft.rfft(noise); fr = np.fft.rfftfreq(n, 1 / SR); spec[(fr < 2000) | (fr > 6500)] = 0
click = np.fft.irfft(spec, n) * env(n, 0.0004, 0.004) + 0.7 * np.sin(2 * np.pi * 1800 * t) * env(n, 0.0003, 0.006)
save("click", click, peak_db=-6.0)

# pop: sin 320→620Hz, 120ms
n = int(0.12 * SR); t = np.arange(n) / SR
f = 320 + (620 - 320) * (t / t[-1]) ** 0.6
pop = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.003, 0.035)
save("pop", pop, peak_db=-6.0)

# swish: nhiễu qua băng thông trượt 700→3500Hz, 450ms
n = int(0.45 * SR); t = np.arange(n) / SR
noise = rng.standard_normal(n)
chunks = 24
out = np.zeros(n)
for k in range(chunks):
    a, b = int(k * n / chunks), int((k + 1) * n / chunks)
    fc = 700 * (3500 / 700) ** (k / (chunks - 1))
    seg = noise[a:b]
    sp = np.fft.rfft(seg); fq = np.fft.rfftfreq(len(seg), 1 / SR)
    sp[(fq < fc * 0.6) | (fq > fc * 1.6)] = 0
    out[a:b] = np.fft.irfft(sp, len(seg))
shape = np.sin(np.pi * np.clip(t / t[-1], 0, 1)) ** 2
save("swish", out * shape, peak_db=-4.0)
print("ok: click.wav pop.wav swish.wav")

# whoosh: chuyển cảnh vừa phải – nhiễu băng thông trượt lên 350→2200Hz, 320ms, mềm, đỉnh -14 dBFS
n = int(0.32 * SR); t = np.arange(n) / SR
noise = rng.standard_normal(n)
out = np.zeros(n); chunks = 20
for k in range(chunks):
    a, b = int(k * n / chunks), int((k + 1) * n / chunks)
    fc = 350 * (2200 / 350) ** (k / (chunks - 1))
    seg = noise[a:b]
    sp = np.fft.rfft(seg); fq = np.fft.rfftfreq(len(seg), 1 / SR)
    sp[(fq < fc * 0.55) | (fq > fc * 1.5)] = 0
    out[a:b] = np.fft.irfft(sp, len(seg))
shape = (np.clip(t / 0.22, 0, 1) ** 2) * np.exp(-np.clip(t - 0.22, 0, None) / 0.05)   # dâng 220ms rồi tắt nhanh ngay điểm cắt
save("whoosh", out * shape, peak_db=-4.0)
print("ok: whoosh.wav")

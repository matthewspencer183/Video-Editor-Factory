#!/usr/bin/env python
"""Giọng đọc MIỄN PHÍ, không cần khóa: Microsoft Edge neural TTS qua thư viện `edge-tts` (đã cài trong .venv).
Tiếng Việt: vi-VN-HoaiMyNeural (nữ), vi-VN-NamMinhNeural (nam). Có mốc TỪ chính xác (WordBoundary) → làm phụ đề không cần Whisper.

  .venv/bin/python -I scripts/tts_free.py voices [--lang vi]
  .venv/bin/python -I scripts/tts_free.py speak --text "Xin chào…" --out Work/voice_free.wav [--voice vi-VN-HoaiMyNeural] [--rate +0%] [--pitch +0Hz] [--volume +0%]
                                              [--file loi_binh.txt] [--gap 0.3] [--norm] [--words] [--fallback-voice vi-VN-NamMinhNeural] [--dry-run]
Kết quả: <out> (WAV 48 kHz mono, hoặc stereo dual-mono nếu --norm) + <out>.chunks.json (mốc từng câu) + (--words) <out>.words.json.

Cách chạy: cắt lời thành CÂU (≤ 280 ký tự), tổng hợp từng câu, ghép với khoảng nghỉ --gap. Dịch vụ đôi khi từ chối một câu cụ thể (NoAudioReceived, đã gặp với
"Rụng tóc sau sinh có bình thường không?") → script tự thử lại: (1) chia đôi câu tại khoảng trắng giữa, đọc hai nửa; (2) nếu vẫn lỗi dùng --fallback-voice.
LƯU Ý: đây là dịch vụ không chính thức, miễn phí, có thể đổi/ngừng bất cứ lúc nào; chất lượng thấp hơn Vbee. Không dùng làm giọng bác sĩ thật mà không ghi chú "giọng đọc AI".
"""
import argparse, asyncio, json, os, re, shutil, subprocess, sys, tempfile, wave

FF = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
CHUNK = 280


def split_text(text, limit=CHUNK):
    text = re.sub(r"[ \t]+", " ", text.replace("\r", "")).strip()
    sents = [s.strip() for s in re.split(r"(?<=[.!?…])\s+|\n+", text) if s.strip()]
    out = []
    for s in sents:
        while len(s) > limit:
            cut = s.rfind(" ", 0, limit); cut = cut if cut > 0 else limit
            out.append(s[:cut].strip()); s = s[cut:].strip()
        if s: out.append(s)
    merged = []
    for s in out:
        if merged and len(merged[-1]) < 25 and len(merged[-1]) + 1 + len(s) <= limit: merged[-1] += " " + s
        else: merged.append(s)
    return merged


async def synth(edge_tts, text, voice, a, words):
    """Trả (bytes mp3, [sự kiện từ])."""
    c = edge_tts.Communicate(text, voice, rate=a.rate, pitch=a.pitch, volume=a.volume, boundary="WordBoundary" if words else "SentenceBoundary")
    audio, ev = bytearray(), []
    async for ch in c.stream():
        if ch["type"] == "audio": audio += ch["data"]
        elif ch["type"] == "WordBoundary": ev.append((ch["offset"] / 1e7, ch["duration"] / 1e7, ch["text"]))
    if not audio: raise RuntimeError("NoAudio")
    return bytes(audio), ev


async def synth_robust(edge_tts, text, a, words):
    last = None
    for voice in [a.voice] + ([a.fallback_voice] if a.fallback_voice else []):
        try:
            return await synth(edge_tts, text, voice, a, words), voice
        except Exception as e:
            last = e
            toks = text.split(" ")
            if len(toks) >= 4:                                                    # chia đôi tại khoảng trắng giữa
                mid = len(toks) // 2
                try:
                    (a1, e1), v1 = await synth_robust(edge_tts, " ".join(toks[:mid]), a, words)
                    (a2, e2), v2 = await synth_robust(edge_tts, " ".join(toks[mid:]), a, words)
                    return ((a1, a2, e1, e2), voice), voice                     # đánh dấu nửa-nửa
                except Exception as e2_:
                    last = e2_
    raise RuntimeError(f"không tổng hợp được: {text[:60]}… ({last})")


def mp3_to_wav(mp3_bytes, dst):
    p = subprocess.run([FF, "-y", "-loglevel", "error", "-i", "pipe:0", "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", dst], input=mp3_bytes, capture_output=True)
    if p.returncode: sys.exit("ffmpeg lỗi: " + p.stderr.decode()[-300:])


def trim_wav(path, thr_db=-45.0, keep=0.05):
    """Cắt khoảng lặng đầu/ đuôi (dịch vụ thêm ~0.1–0.9 s mỗi yêu cầu); trả số giây đã cắt ở ĐẦU để dời mốc từ."""
    import numpy as np
    with wave.open(path) as w:
        sr, n = w.getframerate(), w.getnframes(); x = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768
    hop = int(sr * 0.01); k = len(x) // hop
    db = np.array([20 * np.log10(np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2)) + 1e-9) for i in range(k)])
    loud = np.where(db > thr_db)[0]
    if len(loud) == 0: return 0.0
    a = max(0, (loud[0] * hop) - int(keep * sr)); b = min(n, (loud[-1] + 1) * hop + int(keep * sr))
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x[a:b] * 32768).astype(np.int16).tobytes())
    return a / sr


def wav_len(path):
    with wave.open(path) as w: return w.getnframes() / w.getframerate()


async def run(a):
    try:
        import edge_tts
    except ImportError:
        sys.exit("Thiếu edge-tts: uv pip install --python .venv/bin/python edge-tts")
    text = open(a.file, encoding="utf8").read() if a.file else a.text
    if not text or not text.strip(): sys.exit("Thiếu --text hoặc --file")
    plan = split_text(text)
    print(f"{len(plan)} câu, giọng {a.voice}, rate {a.rate}")
    for i, p in enumerate(plan, 1): print(f"  {i:2d} ({len(p):3d}) {p[:90]}")
    if a.dry_run: return
    tmp = tempfile.mkdtemp(prefix="tts_free_")
    try:
        wavs, chunks, words, t0 = [], [], [], 0.0
        for i, t in enumerate(plan):
            res, voice = await synth_robust(edge_tts, t, a, a.words)
            if isinstance(res[0], tuple):          # nửa-nửa: ghép hai mp3 → wav, dời mốc nửa sau
                (m1, m2, e1, e2), _ = res
                w1, w2 = os.path.join(tmp, f"{i:03d}a.wav"), os.path.join(tmp, f"{i:03d}b.wav")
                mp3_to_wav(m1, w1); mp3_to_wav(m2, w2)
                l1, l2 = trim_wav(w1), trim_wav(w2)
                w = os.path.join(tmp, f"{i:03d}.wav"); concat([w1, w2], 0.12, w)
                ev = [(s - l1, d, x) for s, d, x in e1] + [(s - l2 + wav_len(w1) + 0.12, d, x) for s, d, x in e2]
            else:
                mp3, ev = res[0], res[1]
                w = os.path.join(tmp, f"{i:03d}.wav"); mp3_to_wav(mp3, w)
                lead = trim_wav(w); ev = [(s - lead, d, x) for s, d, x in ev]
            wavs.append(w); d = wav_len(w)
            chunks.append({"text": t, "start": round(t0, 3), "end": round(t0 + d, 3), "voice": voice})
            for s, du, x in ev: words.append({"w": x, "s": round(max(t0, t0 + s), 3), "e": round(max(t0, t0 + s + du), 3)})
            print(f"  câu {i+1}/{len(plan)} xong ({d:.2f}s)", flush=True)
            t0 += d + a.gap
        raw = os.path.join(tmp, "all.wav"); concat(wavs, a.gap, raw)
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        if a.norm:
            r = subprocess.run([FF, "-y", "-loglevel", "error", "-i", raw, "-af", "loudnorm=I=-15.4:TP=-5:LRA=7,pan=stereo|c0=c0|c1=c0", "-ar", "48000", a.out], capture_output=True, text=True)
            if r.returncode: sys.exit("ffmpeg lỗi: " + r.stderr[-300:])
        else:
            shutil.copy(raw, a.out)
        json.dump({"voice": a.voice, "gap": a.gap, "chunks": chunks}, open(a.out + ".chunks.json", "w"), ensure_ascii=False, indent=1)
        if a.words: json.dump(words, open(a.out + ".words.json", "w"), ensure_ascii=False, indent=1)
        print(f"Xong: {a.out} ({wav_len(a.out):.1f}s)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def concat(paths, gap, dst):
    sr = 48000
    with wave.open(dst, "wb") as out:
        out.setnchannels(1); out.setsampwidth(2); out.setframerate(sr)
        for i, p in enumerate(paths):
            with wave.open(p) as w: out.writeframes(w.readframes(w.getnframes()))
            if i < len(paths) - 1 and gap > 0: out.writeframes(b"\x00\x00" * int(sr * gap))


async def voices(a):
    import edge_tts
    for v in await edge_tts.list_voices():
        if v["Locale"].lower().startswith(a.lang.lower()):
            print(f"{v['ShortName']:28s} {v['Gender']:7s} {v['Locale']}  {', '.join(v.get('VoiceTag', {}).get('ContentCategories', []))}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("speak")
    s.add_argument("--text"); s.add_argument("--file"); s.add_argument("--out", required=True)
    s.add_argument("--voice", default="vi-VN-HoaiMyNeural"); s.add_argument("--fallback-voice")
    s.add_argument("--rate", default="+0%"); s.add_argument("--pitch", default="+0Hz"); s.add_argument("--volume", default="+0%")
    s.add_argument("--gap", type=float, default=0.3); s.add_argument("--norm", action="store_true"); s.add_argument("--words", action="store_true"); s.add_argument("--dry-run", action="store_true")
    v = sp.add_parser("voices"); v.add_argument("--lang", default="vi")
    a = ap.parse_args()
    asyncio.run(run(a) if a.cmd == "speak" else voices(a))


if __name__ == "__main__":
    main()

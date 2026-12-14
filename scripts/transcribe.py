#!/usr/bin/env python
"""Phiên âm clip thô -> JSON từng từ có mốc thời gian (faster-whisper).

Chạy:  VIDEO_DIR=Projects/<DựÁn>/<Series>/Videos/<video> .venv/bin/python -I scripts/transcribe.py <video>/Raw/clip.mov [--model small] [--lang vi]
Ra:    <video>/Work/<tên>.words.json (nếu không đặt VIDEO_DIR: output/<tên>.words.json)  = {"duration":..., "words":[{"s","e","w"}...], "segments":[...]}
Dùng JSON này để (1) cắt khoảng lặng, (2) gom cụm phụ đề 2–4 từ, (3) đặt from/durationInFrames.
Lưu ý: Whisper tiếng Việt hay nghe sai tên riêng/thuật ngữ (Brand, Brand, AHA/BHA) – luôn đối chiếu kịch bản gốc.
"""
import argparse, json, pathlib, sys
from faster_whisper import WhisperModel

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("--model", default="small")  # small đủ nhanh; large-v3 chính xác hơn nhưng chậm/nặng
ap.add_argument("--lang", default="vi")
a = ap.parse_args()

src = pathlib.Path(a.src)
import os
_v = os.environ.get("VIDEO_DIR")
out = (pathlib.Path(_v) / "Work" if _v else pathlib.Path("output")) / (src.stem + ".words.json")
out.parent.mkdir(exist_ok=True)

model = WhisperModel(a.model, device="cpu", compute_type="int8")
segs, info = model.transcribe(str(src), language=a.lang, word_timestamps=True, beam_size=5)
segments, words = [], []
for s in segs:
    ws = [{"s": round(w.start, 3), "e": round(w.end, 3), "w": w.word.strip()} for w in s.words]
    segments.append({"s": round(s.start, 3), "e": round(s.end, 3), "t": s.text.strip()})
    words += ws
out.write_text(json.dumps({"duration": round(info.duration, 3), "words": words, "segments": segments}, ensure_ascii=False, indent=1))
print(f"{len(words)} từ, {info.duration:.1f}s -> {out}", file=sys.stderr)

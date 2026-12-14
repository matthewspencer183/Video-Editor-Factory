#!/usr/bin/env python
"""Phiên âm có xác suất từng từ (để dò từ nghi ngờ). Dùng:
   .venv/bin/python -I scripts/transcribe_probs.py <video>/Work/raw16k.wav <video>/Work/words_large.json [model]
Có VAD (xem tham số) để tránh bỏ sót đoạn lời."""
import json, sys
from faster_whisper import WhisperModel
src, out = sys.argv[1], sys.argv[2]
model = sys.argv[3] if len(sys.argv) > 3 else "large-v3"
m = WhisperModel(model, device="cpu", compute_type="int8")
segs, info = m.transcribe(src, language="vi", word_timestamps=True, beam_size=5,
                          condition_on_previous_text=False,
                          # VAD + ngưỡng thoáng: large-v3 không VAD từng bỏ sót ~25s lời ở giữa clip
                          vad_filter=True, vad_parameters={"min_silence_duration_ms": 250, "speech_pad_ms": 200, "threshold": 0.3},
                          no_speech_threshold=0.95, log_prob_threshold=-2.0, compression_ratio_threshold=3.0,
                          initial_prompt="Bác sĩ da liễu nói về chăm sóc da tại Brand.")
S, W = [], []
for s in segs:
    S.append({"s": round(s.start, 3), "e": round(s.end, 3), "t": s.text.strip()})
    for w in s.words:
        W.append({"s": round(w.start, 3), "e": round(w.end, 3), "w": w.word.strip(), "p": round(w.probability, 3)})
json.dump({"model": model, "duration": info.duration, "segments": S, "words": W}, open(out, "w"), ensure_ascii=False, indent=1)
print(model, len(W), "words", file=sys.stderr)

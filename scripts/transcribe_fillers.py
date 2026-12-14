#!/usr/bin/env python
"""Phiên âm GIỮ tiếng ngập ngừng (ờ, ừm, à, ậm...) để cắt ậm ừ. Dùng: transcribe_fillers.py <voice16k.wav> <out.json> ["gợi ý thuật ngữ"] [model]
Whisper thường bỏ "ờ/ừ"; initial_prompt có sẵn các tiếng đó + condition_on_previous_text=False + VAD thoáng để giữ lại."""
import json, sys
from faster_whisper import WhisperModel
src, out = sys.argv[1], sys.argv[2]
terms = sys.argv[3] if len(sys.argv) > 3 else ""
model = sys.argv[4] if len(sys.argv) > 4 else "large-v3"
prompt = ("Ờ, ừm, thì là, ờ... mình nói là, ừ, à, ậm, ờ thì, ừ thì, hừm. " + terms).strip()
m = WhisperModel(model, device="cpu", compute_type="int8")
segs, info = m.transcribe(src, language="vi", word_timestamps=True, beam_size=5, condition_on_previous_text=False,
                          vad_filter=True, vad_parameters={"min_silence_duration_ms": 500, "speech_pad_ms": 300, "threshold": 0.2},
                          no_speech_threshold=0.95, log_prob_threshold=-2.0, compression_ratio_threshold=3.0, initial_prompt=prompt)
S, W = [], []
for s in segs:
    S.append({"s": round(s.start, 3), "e": round(s.end, 3), "t": s.text.strip()})
    for w in s.words:
        W.append({"s": round(w.start, 3), "e": round(w.end, 3), "w": w.word.strip(), "p": round(w.probability, 3)})
json.dump({"model": model, "duration": info.duration, "segments": S, "words": W}, open(out, "w"), ensure_ascii=False, indent=1)
print(model, len(W), "words", file=sys.stderr)

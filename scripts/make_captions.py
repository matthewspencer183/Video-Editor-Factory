#!/usr/bin/env python
"""Từ bản phiên âm large-v3 + đáp án của người dùng -> từ đã sửa, canh lại mốc theo khoảng lặng thật,
đổi sang trục thời gian bản dựng, rồi chia cụm phụ đề 2–4 từ.

Chạy: VIDEO_DIR=Projects/<DựÁn>/<Series>/Videos/<video> .venv/bin/python -I scripts/make_captions.py
Vào: <video>/Work/words_large.json, raw48k.wav, cut_report.json; FIX_AT + PHRASES trong <video>/edit_config.py
Ra:   <video>/Work/words_final.json, captions.json
"""
import json, os, re, sys, wave
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _video import W, cfg

FPS = 30
CUT = json.load(open(W + "cut_report.json"))["segments"]


def load_gaps(path, min_s):
    """Khoảng lặng thật (<-52 dB, >= min_s giây) của một file wav, theo bước 10ms."""
    wv = wave.open(path); sr = wv.getframerate(); ch = wv.getnchannels()
    x = np.frombuffer(wv.readframes(wv.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    if ch > 1: x = x.reshape(-1, ch).mean(1)
    hop = int(sr * 0.01); n = len(x) // hop
    db = np.array([20 * np.log10(np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2)) + 1e-9) for i in range(n)])
    quiet = db < -52
    gaps, i = [], 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]: j += 1
            if (j - i) * 0.01 >= min_s - 1e-9: gaps.append((i / 100, j / 100))
            i = j
        else:
            i += 1
    return gaps


def refine(ws, gaps):
    """Canh lại mốc từ Whisper theo khoảng lặng thật: từ không bắt đầu/kết thúc trong im lặng."""
    out = [dict(w) for w in ws]
    for k, w in enumerate(out):
        s, e = w["s"], w["e"]
        for a, b in gaps:
            if a <= s < b: s = b                       # từ bắt đầu trong khoảng lặng -> đẩy về lúc có tiếng
            elif a < e <= b: e = a                     # từ kết thúc trong khoảng lặng -> kéo về lúc hết tiếng
            elif s < a and b < e:                      # khoảng lặng nằm giữa từ -> giữ nửa dài hơn
                if (a - s) >= (e - b): e = a
                else: s = b
        for a, b in gaps:                              # tiếng bắt đầu ngay sau khoảng lặng, từ whisper trễ <=0.2s
            if s - 0.2 <= b <= s and (k == 0 or out[k - 1]["e"] <= a + 0.03): s = b
            if e <= a <= e + 0.2 and (k == len(out) - 1 or out[k + 1]["s"] >= b - 0.03): e = a
        if e - s < 0.06: e = s + 0.06
        w["s"], w["e"] = round(s, 3), round(e, 3)
    for k in range(1, len(out)):                        # đơn điệu
        if out[k]["s"] < out[k - 1]["e"]: out[k]["s"] = out[k - 1]["e"]
        if out[k]["e"] <= out[k]["s"]: out[k]["e"] = out[k]["s"] + 0.06
    return out


# Hai nguồn từ: (1) mặc định = phiên âm trên trục THÔ (words_large.json) rồi đổi sang trục dựng; (2) EDIT_WORDS=<json> = phiên âm làm trực tiếp trên
# tiếng đã cắt (voice_cut.wav, mốc thuộc trục dựng; dùng khi cắt nhiều/ghép lại câu). (2): cfg.FIX_WORD = {chữ Whisper nghe (thường, bỏ dấu câu): chữ đúng, "" = xóa};
# cfg.DROP_EDIT = [(thời điểm làm tròn 2 số, từ), …] xóa đúng từ ảo; tự bỏ "ờ/ừm".
EDIT_WORDS = os.environ.get("EDIT_WORDS")
if EDIT_WORDS:
    final = [dict(w=w["w"], s=w["s"], e=w["e"], p=w.get("p", 1.0)) for w in json.load(open(EDIT_WORDS))]
    FIXW = getattr(cfg, "FIX_WORD", {})
    DROP = set(getattr(cfg, "DROP_EDIT", []))
    final = [w for w in final if (round(w["s"], 2), w["w"]) not in DROP]
    FIXE = getattr(cfg, "FIX_EDIT", {})   # {(thời điểm làm tròn 2 số trên trục dựng, từ Whisper): chữ đúng} – sửa đúng một từ theo mốc ("" = xóa)
    final = [dict(w, w=FIXE.get((round(w["s"], 2), w["w"]), w["w"])) for w in final]
    final = [dict(w, w=FIXW.get(w["w"].strip(".,?! ").lower(), w["w"])) for w in final]
    final = [w for w in final if w["w"] != "" and w["w"].strip(".,?! ").lower() not in ("ờ", "ừm", "ừ", "ờm", "à")]
    final = refine(final, load_gaps(W + "voice_cut.wav", 0.06))
    for w in final: w["p"] = w.get("p", 1.0)
    json.dump(final, open(W + "words_final.json", "w"), ensure_ascii=False, indent=1)
else:
    # ── Đáp án người dùng (đã xác nhận trong chat) ──────────────────────────────────────────────
    FIX_AT = cfg.FIX_AT
    words = json.load(open(W + "words_large.json"))["words"]
    TIME_AT = getattr(cfg, "TIME_AT", {})   # {(thời điểm gốc làm tròn 2 số, từ): (bắt đầu, kết thúc)} – chỉnh mốc từ Whisper nghe lệch quanh điểm cắt
    for w in words:
        k = (round(w["s"], 2), w["w"])
        if k in TIME_AT:
            w["s"], w["e"] = TIME_AT[k]
        if k in FIX_AT:
            w["w"] = FIX_AT[k]
    words = [w for w in words if w["w"] != ""]   # FIX_AT: đáp án "" = xóa từ (vd gộp "mắc môn" → "hormone")
    _x = []                                       # FIX_AT: đáp án nhiều từ ("rơi trên") -> tách ra, chia đều thời lượng của từ gốc
    for w in words:
        parts = w["w"].split()
        if len(parts) <= 1: _x.append(w); continue
        d = (w["e"] - w["s"]) / len(parts)
        for i, t in enumerate(parts): _x.append(dict(w, w=t, s=round(w["s"] + i * d, 3), e=round(w["s"] + (i + 1) * d, 3)))
    words = _x
    words = refine(words, load_gaps(W + "raw48k.wav", 0.12))

    # ── Đổi sang trục thời gian bản dựng; bỏ từ nằm ngoài đoạn giữ ──────────────────────────────
    def to_edit(t):
        for sg in CUT:
            if sg.get("skip"): continue               # đoạn câu hỏi (hình mờ + chữ gõ): không làm phụ đề
            if sg["raw_in"] - 0.02 <= t <= sg["raw_out"] + 0.02:
                return sg["edit_in"] + (t - sg["raw_in"])
        return None

    final = []
    for w in words:
        a, b = to_edit(w["s"] + 1e-6), to_edit(w["e"] - 1e-6)
        if a is None or b is None: continue
        final.append(dict(w=w["w"], s=round(a, 3), e=round(b, 3), p=w["p"]))
    json.dump(final, open(W + "words_final.json", "w"), ensure_ascii=False, indent=1)


# ── Chia cụm thủ công theo ý nghĩa (pre = dòng phụ nhỏ trên, bold = dòng nhấn IN HOA, post = dòng phụ dưới) ──
# Mỗi cụm nuốt đúng số từ của nó theo thứ tự; script kiểm tra khớp 100% với bản phiên âm đã sửa.
PHRASES = cfg.PHRASES


def clean(w):
    return re.sub(r"[.,?!]", "", w).lower()


idx, caps = 0, []
for k, ph in enumerate(PHRASES):
    pre, bold, post = ph[:3]; mark = bool(len(ph) > 3 and ph[3])    # phần tử thứ 4 (True) = cụm nhấn mạnh (highlight màu)
    toks = [clean(t) for t in (pre + " " + bold + " " + post).split()]
    chunk = final[idx: idx + len(toks)]
    got = [clean(w["w"]) for w in chunk]
    assert got == toks, f"cụm {k+1}: mong {toks} nhưng có {got}"
    idx += len(toks)
    pre_n = len(pre.split())
    caps.append(dict(i=k + 1, start=chunk[0]["s"], last_end=chunk[-1]["e"], pre=pre, bold=bold.upper(), post=post,
                     bold_start=round(chunk[pre_n]["s"], 3) if bold else None,   # lúc từ nhấn bắt đầu được nói -> click
                     words=[w["w"] for w in chunk], mark=mark))
assert idx == len(final), f"còn {len(final) - idx} từ chưa vào cụm"
for k, c in enumerate(caps):
    nxt = caps[k + 1]["start"] if k + 1 < len(caps) else None
    end = c["last_end"] + 0.15
    if nxt is not None and nxt - c["last_end"] < 0.3: end = nxt            # nói liền -> nối tiếp, không nhấp nháy
    c["end"] = round(min(end, c["start"] + getattr(cfg, "MAX_CAPTION_S", 2.2)), 3)
    c["start"] = round(c["start"], 3)
    del c["last_end"]
json.dump(caps, open(W + "captions.json", "w"), ensure_ascii=False, indent=1)
print(len(final), "từ ->", len(caps), "cụm")
for c in caps:
    print(f'{c["i"]:3d} {c["start"]:6.2f}-{c["end"]:6.2f}  [{c["pre"]}] {c["bold"]} [{c["post"]}]')

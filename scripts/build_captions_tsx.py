#!/usr/bin/env python
"""Sinh <cfg.COMPOSITION_DIR>/Captions.tsx từ <video>/Work/captions.json.

Mỗi cụm = <Sequence> + <Pop> (+ tiếng click CHỈ khi chạy với --click; mặc định KHÔNG, vì click mỗi cụm nghe như póc póc liên tục) + các <Interactive.P> literal (kéo thả / sửa chữ trong Studio).
CẢNH BÁO: file sinh ra sẽ bị Studio ghi đè khi bạn chỉnh tay. Script này từ chối ghi đè nếu file đã tồn tại,
trừ khi chạy với --force (sẽ mất chỉnh sửa tay).
Chạy: VIDEO_DIR=Projects/<DựÁn>/<Series>/Videos/<video> .venv/bin/python -I scripts/build_captions_tsx.py [--force]
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _video import W, cfg

FPS = 30
OUT = cfg.COMPOSITION_DIR + "/Captions.tsx"
caps = json.load(open(W + "captions.json"))
if os.path.exists(OUT) and "--force" not in sys.argv:
    sys.exit(f"{OUT} đã tồn tại (có thể chứa chỉnh sửa tay). Dùng --force để ghi đè.")

HEAD = """import React from 'react';
import {Interactive, Sequence} from 'remotion';
import {loadFont} from '@remotion/google-fonts/Inter';
import {Pop} from '../../lib/Pop';

loadFont('normal', {weights: ['500', '600', '800', '900'], subsets: ['vietnamese', 'latin', 'latin-ext']});

/**
 * PHỤ ĐỀ TỪNG CỤM (2–4 từ, bám mốc từ của Whisper, đã canh theo khoảng lặng thật).
 * Dòng phụ nhỏ (Inter 500, thường) + dòng nhấn IN HOA (Inter 800), trắng, bóng nhẹ. Không có tiếng click (SFX chỉ dùng cho popup quan trọng).
 * Chọn lớp trong Timeline → kéo trên canvas để dời, sửa chữ trong panel, kéo mép Sequence để đổi thời gian.
 * (File do scripts/build_captions_tsx.py sinh ra lần đầu; sau đó là của bạn.)
 */
export const Captions: React.FC = () => {
  return (
    <>
"""
TAIL = """    </>
  );
};
"""

SHADOW = "'0 2px 4px rgba(0,0,0,0.45), 0 6px 18px rgba(0,0,0,0.40)'"


def fit(text, size, weight):
    """Co chữ cho vừa khung phụ đề (rộng tối đa 940px, an toàn lề): ước lượng bề rộng Inter (HOA đậm ≈0.70em/ký tự, thường ≈0.55em)."""
    k = 0.70 if weight >= 800 else 0.56 if weight >= 600 else 0.54
    return int(max(36, min(size, 940 / (max(len(text), 1) * k))))


def p(name, text, y, size, weight, color='#FFFFFF'):
    size = fit(text, size, weight)
    return f"""          <Interactive.P
            name="{name}"
            style={{{{
              position: 'absolute',
              left: 0,
              top: 0,
              translate: '60px {y}px',
              width: 960,
              margin: 0,
              textAlign: 'center',
              fontFamily: 'Inter, sans-serif',
              fontWeight: {weight},
              fontSize: {size},
              lineHeight: 1.1,
              color: '{color}',
              textShadow: {SHADOW},
              whiteSpace: 'nowrap',
            }}}}
          >
            {text}
          </Interactive.P>
"""


def bold_size(t, hook):
    return 88 if hook else 74      # một cỡ cố định (co lại tự động nếu tràn khung) – không đổi cỡ theo từng cụm


body = []
for k, c in enumerate(caps):
    a = round(c["start"] * FPS)
    b = round(c["end"] * FPS)
    dur = max(9, b - a)
    nxt = round(caps[k + 1]["start"] * FPS) if k + 1 < len(caps) else None
    out_frames = 0 if (nxt is not None and nxt <= a + dur + 1) else 3
    hook = c["start"] < 2.7
    yb = int(os.environ.get('HOOK_YB', 1060)) if hook else int(os.environ.get('BODY_YB', 1290))   # đầu video né thẻ tên; sau đó giữa ngực (HOOK_YB/BODY_YB đổi theo khung hình từng video)
    pre, bold, post = c["pre"], c["bold"], c["post"]
    n = f"Cụm {c['i']:02d}"
    els = []
    if bold:
        size = bold_size(bold, hook)
        if pre: els.append(p(f"{n} phụ", pre, yb - 66, 46, 500))
        els.append(p(f"{n} nhấn", bold, yb, size, 800, '#FFFFFF'))   # cụm nhấn mạnh (PHRASES phần tử thứ 4 = True) → vẫn TRẮNG (người dùng không muốn màu vàng)
        if post: els.append(p(f"{n} phụ dưới", post, yb + round(size * 1.12) + 4, 46, 500))
    elif post:
        els.append(p(f"{n} dòng 1", pre, yb - 20, 54, 600))   # cụm không nhấn, 2 dòng
        els.append(p(f"{n} dòng 2", post, yb + 44, 54, 600))
    else:
        els.append(p(f"{n} phụ", pre, yb + 6, 56, 600))   # cụm chỉ có lời nối: một dòng phụ to hơn chút
    label = (bold or pre)[:28]
    click = ""
    if "--click" in sys.argv and bold and c.get("bold_start") is not None:
        off = max(0, round(c["bold_start"] * FPS) - a)
        click = f"        <Sequence from={{{off}}} durationInFrames={{6}}>\n          <Audio src={{staticFile('sfx/click.wav')}} volume={{0.5}} />\n        </Sequence>\n"
    body.append(f"""      <Sequence name="{n} · {label}" from={{{a}}} durationInFrames={{{dur}}}>
{click}        <Pop frames={{5}} rise={{0}} outFrames={{{out_frames}}} durationInFrames={{{dur}}}>
{''.join(els)}        </Pop>
      </Sequence>
""")

open(OUT, "w", encoding="utf8").write(HEAD + "\n".join(body) + TAIL)
print("ghi", OUT, len(caps), "cụm")

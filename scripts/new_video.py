#!/usr/bin/env python
"""Tạo thư mục cho một video mới: Raw/ Ref/ Output/ Work/ Broll/ (ảnh minh họa popup) + brief.md + edit_config.py (mẫu).

Chạy: .venv/bin/python -I scripts/new_video.py <DựÁn> <Series> <slug-video> [--title "Tên hiển thị"]
Ví dụ: .venv/bin/python -I scripts/new_video.py Brand Name 2026-11_massage-mat --title "Massage mặt tại nhà"
Quy ước tên: không dấu, không khoảng trắng (slug), ví dụ 2026-11_rung-toc-sau-sinh.
"""
import argparse, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("project"); ap.add_argument("series"); ap.add_argument("slug")
ap.add_argument("--title", default="")
a = ap.parse_args()

series = ROOT / "Projects" / a.project / a.series
if not series.is_dir():
    sys.exit(f"Chưa có series: {series}\nCác series hiện có:\n" + "\n".join(
        "  " + str(p.relative_to(ROOT / "Projects")) for p in sorted((ROOT / "Projects").glob("*/*")) if p.is_dir() and p.name != "Assets"))
v = series / "Videos" / a.slug
if v.exists():
    sys.exit(f"Đã có: {v}")
for d in ("Raw", "Ref", "Output", "Work", "Broll"):
    (v / d).mkdir(parents=True)
title = a.title or a.slug
(v / "brief.md").write_text(f"""# {title}

- Dự án / series: {a.project} / {a.series}
- Thư mục: Projects/{a.project}/{a.series}/Videos/{a.slug}
- Composition Remotion: (điền ID, ví dụ XxxYyy)
- Trạng thái: mới tạo, chưa có clip thô

## Chủ đề / mục tiêu
(ghi ngắn)

## Từ nghi ngờ đã chốt với người dùng (trước khi đốt phụ đề)
(ghi lại để lần sau khỏi hỏi lại)

## Ghi chú riêng
""", encoding="utf8")
(v / "edit_config.py").write_text('''"""Cấu hình DỰNG riêng của video (đọc bởi scripts/cut_master.py, make_captions.py, build_captions_tsx.py qua scripts/_video.py)."""

COMPOSITION_DIR = "src/compositions/XxxYyy"   # thư mục composition Remotion (build_captions_tsx.py ghi Captions.tsx vào đây)

# ── CẮT: tên file trong Raw/, các đoạn giữ (khung bắt đầu, khung kết thúc, lý do) ở 30fps, crop 9:16 quanh gương mặt ──
SRC = "clip.mov"
SEGS = [
    # (0, 300, "lý do chọn điểm cắt"),
]
CROP = dict(w=1600, h=2844, x=380, y=400)

# ── PHỤ ĐỀ: sửa từ Whisper nghe sai {(thời điểm gốc làm tròn 2 số, từ Whisper): từ đúng} và chia cụm (pre, bold, post) ──
FIX_AT = {}
PHRASES = []
''', encoding="utf8")
print("ok", v.relative_to(ROOT))
print("Thả clip thô vào:", (v / "Raw").relative_to(ROOT))

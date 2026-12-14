#!/usr/bin/env python
"""Tạo ảnh minh họa popup bằng model ảnh GPT của OpenAI (mặc định gpt-image-1) từ <video>/image_prompts.json -> <video>/Broll/<name>.png.

Khóa API KHÔNG dán vào chat. Tự đặt trong Terminal của bạn trước khi chạy:
  export OPENAI_API_KEY="sk-..."
Chạy:  VIDEO_DIR=Projects/<DựÁn>/<Series>/Videos/<video> .venv/bin/python -I scripts/gen_image.py [tên ...] [--model gpt-image-1] [--quality medium] [--force]
Không tên = tạo tất cả ảnh chưa có. Mỗi ảnh tính phí theo bảng giá của OpenAI.
"""
import argparse, base64, json, os, sys, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _video import VIDEO

ap = argparse.ArgumentParser()
ap.add_argument("names", nargs="*")
ap.add_argument("--model", default="gpt-image-1")
ap.add_argument("--quality", default="medium", choices=["low", "medium", "high", "auto"])
ap.add_argument("--force", action="store_true")
a = ap.parse_args()

key = os.environ.get("OPENAI_API_KEY")
if not key:
    sys.exit('Thiếu OPENAI_API_KEY. Trong Terminal của bạn: export OPENAI_API_KEY="sk-..."  (không dán khóa vào chat)')
items = json.load(open(VIDEO / "image_prompts.json", encoding="utf8"))
out_dir = VIDEO / "Broll"
out_dir.mkdir(exist_ok=True)
for it in items:
    if a.names and it["name"] not in a.names:
        continue
    out = out_dir / (it["name"] + ".png")
    if out.exists() and not a.force:
        print("đã có", out.name, "(dùng --force để tạo lại)")
        continue
    body = json.dumps({"model": a.model, "prompt": it["prompt"], "size": it.get("size", "1024x1024"), "quality": a.quality, "n": 1}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/images/generations", data=body,
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"{it['name']}: lỗi {e.code}: {e.read().decode()[:400]}")
    out.write_bytes(base64.b64decode(data["data"][0]["b64_json"]))
    print("ok", out)

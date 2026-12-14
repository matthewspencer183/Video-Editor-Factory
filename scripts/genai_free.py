#!/usr/bin/env python
"""Tạo ảnh bằng AI MIỄN PHÍ (popup minh họa, nền, ảnh bìa) – không cần trả tiền; mọi ảnh ghi kèm <out>.json (prompt, nguồn, seed) để gắn nhãn "AI".

Nguồn:
  pollinations  (không cần khóa; giới hạn miễn phí ≈ 1 ảnh / 45 giây / IP, có lúc "Classic API at its limit" → script tự chờ rồi thử lại.
                 Gói miễn phí: ĐÓNG DẤU ở góc dưới (script tự cắt dải 64 px dưới), chất lượng/ bám prompt thấp – thử vài --seed và chọn ảnh tốt)
  huggingface   (cần HF_TOKEN miễn phí: https://huggingface.co/settings/tokens ; FLUX.1-schnell qua Inference Providers, có hạn mức miễn phí/ tháng)
  horde         (AI Horde, cộng đồng, khóa ẩn danh 0000000000 hoặc HORDE_API_KEY; HÀNG ĐỢI có thể dài, ảnh ≤ 512×512 cho ẩn danh)
Khóa (nếu dùng) do người dùng tự `export` trong Terminal, không dán vào chat.

Dùng:
  .venv/bin/python -I scripts/genai_free.py image "hair follicle cross-section" --style popup --out Projects/…/Broll/follicle.png [--provider pollinations] [--w 1024 --h 1024] [--seed 7] [--wait 180]
  .venv/bin/python -I scripts/genai_free.py image "…" --style photo --out …    # --style: popup (minh họa phẳng nền trắng, không chữ) | icon | photo | raw (không thêm gì)
  Sau đó tách nền để làm popup: .venv/bin/python -I scripts/remove_bg.py image in.png out_cutout.png
"""
import argparse, base64, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

UA = "AgentVideo/1.0 (video editing assistant)"
STYLES = {
    "popup": "{p}, flat vector illustration, clean simple shapes, soft pastel colors with brand blue #1E90FF accents, centered subject, plain white background, no text, no letters, no watermark",
    "icon": "{p}, minimal flat icon, single subject, bold simple shapes, solid colors, centered, plain white background, no text, no watermark",
    "photo": "{p}, realistic photo, natural soft light, clean clinic setting, shallow depth of field, high detail, no text, no watermark, no people's faces",
    "raw": "{p}",
}


def get(url, headers=None, data=None, method=None, timeout=180):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, **(headers or {})}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(), r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers.get("Content-Type", "")


def to_real_format(data, out):
    """Dịch vụ có thể trả WebP/JPEG; đổi đúng định dạng theo đuôi file (.png/.jpg) bằng ffmpeg."""
    import subprocess
    ext = os.path.splitext(out)[1].lower()
    magic = "png" if data[:4] == b"\x89PNG" else "jpg" if data[:2] == b"\xff\xd8" else "webp" if data[8:12] == b"WEBP" else "?"
    want = "png" if ext == ".png" else "jpg" if ext in (".jpg", ".jpeg") else magic
    if magic == want or magic == "?": return data
    codec = ["-c:v", "png"] if want == "png" else ["-c:v", "mjpeg", "-q:v", "2"]
    p = subprocess.run(["/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg", "-loglevel", "error", "-i", "pipe:0", "-f", "image2pipe"] + codec + ["pipe:1"], input=data, capture_output=True)
    return p.stdout if p.returncode == 0 and p.stdout else data


def save(data, out, meta):
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    data = to_real_format(data, out)
    open(out, "wb").write(data)
    json.dump({**meta, "generated": time.strftime("%Y-%m-%d %H:%M"), "ai_generated": True}, open(out + ".json", "w"), ensure_ascii=False, indent=1)
    print(f"Xong: {out} ({len(data)/1024:.0f} KB) – ghi chú nguồn: {out}.json")


def crop_bottom(data, w, h, px):
    """Gói miễn phí của Pollinations đóng dấu 'pollinations.ai' ở góc dưới → yêu cầu cao hơn px rồi cắt dải dưới."""
    import subprocess
    p = subprocess.run(["/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg", "-loglevel", "error", "-i", "pipe:0", "-vf", f"crop={w}:{h}:0:0", "-f", "image2pipe", "-c:v", "mjpeg", "-q:v", "2", "pipe:1"], input=data, capture_output=True)
    return p.stdout if p.returncode == 0 and p.stdout else data


def pollinations(prompt, a):
    pad = 0 if os.environ.get("POLLINATIONS_KEY") else 64
    q = {"width": a.w, "height": a.h + pad, "seed": a.seed, "nologo": "true", "model": a.model or "flux"}
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt) + "?" + urllib.parse.urlencode(q)
    t0 = time.time()
    while True:
        code, data, ctype = get(url)
        if code == 200 and ctype.startswith("image/"): return crop_bottom(data, a.w, a.h, pad) if pad else data
        msg = data[:300].decode("utf8", "replace")
        m = re.search(r"Retry after (\d+)s", msg)
        if code in (402, 429, 503) and m and time.time() - t0 + int(m.group(1)) < a.wait:
            w = int(m.group(1)) + 2
            print(f"  Pollinations bận/ giới hạn miễn phí – chờ {w}s rồi thử lại…", flush=True); time.sleep(w); continue
        sys.exit(f"Pollinations lỗi HTTP {code}: {msg}")


def huggingface(prompt, a):
    tok = os.environ.get("HF_TOKEN") or sys.exit("Thiếu HF_TOKEN (miễn phí, tạo ở https://huggingface.co/settings/tokens; tự export trong Terminal).")
    model = a.model or "black-forest-labs/FLUX.1-schnell"
    code, data, ctype = get(f"https://router.huggingface.co/hf-inference/models/{model}", {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
                            json.dumps({"inputs": prompt, "parameters": {"width": a.w, "height": a.h, "seed": a.seed}}).encode(), "POST")
    if code == 200 and ctype.startswith("image/"): return data
    sys.exit(f"HuggingFace lỗi HTTP {code}: {data[:300].decode('utf8', 'replace')}")


def horde(prompt, a):
    key = os.environ.get("HORDE_API_KEY", "0000000000")
    w, h = min(a.w, 512), min(a.h, 512)
    body = {"prompt": prompt, "params": {"width": w - w % 64, "height": h - h % 64, "steps": 20, "n": 1, "seed": str(a.seed)}, "nsfw": False, "r2": True, "shared": False}
    if True: body["models"] = [a.model or "Deliberate"]            # xem danh sách: GET https://aihorde.net/api/v2/status/models?type=image (vd "Deliberate", "AlbedoBase XL (SDXL)", "ICBINP - I Can't Believe It's Not Photography")
    code, data, _ = get("https://aihorde.net/api/v2/generate/async", {"apikey": key, "Content-Type": "application/json", "Client-Agent": "agent-video:1:local"}, json.dumps(body).encode(), "POST")
    if code not in (200, 202): sys.exit(f"AI Horde lỗi HTTP {code}: {data[:300].decode('utf8', 'replace')}")
    rid = json.loads(data)["id"]; print("  AI Horde xếp hàng:", rid, flush=True)
    t0 = time.time()
    while time.time() - t0 < a.wait:
        time.sleep(4)
        code, data, _ = get(f"https://aihorde.net/api/v2/generate/check/{rid}")
        j = json.loads(data or b"{}")
        if j.get("done"): break
        print(f"  hàng đợi: vị trí {j.get('queue_position')}, chờ ~{j.get('wait_time')}s", flush=True)
    else:
        sys.exit("Hết thời gian chờ AI Horde (tăng --wait).")
    code, data, _ = get(f"https://aihorde.net/api/v2/generate/status/{rid}")
    img = json.loads(data)["generations"][0]["img"]
    if img.startswith("http"):
        code, b, _ = get(img); return b
    return base64.b64decode(img)


PROV = {"pollinations": pollinations, "huggingface": huggingface, "horde": horde}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    i = sp.add_parser("image"); i.add_argument("prompt"); i.add_argument("--out", required=True)
    i.add_argument("--provider", choices=list(PROV), default="pollinations"); i.add_argument("--style", choices=list(STYLES), default="popup")
    i.add_argument("--w", type=int, default=1024); i.add_argument("--h", type=int, default=1024); i.add_argument("--seed", type=int, default=7)
    i.add_argument("--model"); i.add_argument("--wait", type=int, default=180, help="tối đa chờ (giây) khi bị giới hạn/ hàng đợi")
    a = ap.parse_args()
    prompt = STYLES[a.style].format(p=a.prompt)
    print("Prompt:", prompt)
    data = PROV[a.provider](prompt, a)
    save(data, a.out, {"provider": a.provider, "prompt": prompt, "user_prompt": a.prompt, "style": a.style, "seed": a.seed, "size": f"{a.w}x{a.h}", "model": a.model})


if __name__ == "__main__":
    main()

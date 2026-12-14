#!/usr/bin/env python
"""Tìm và tải ảnh / icon / video miễn phí (dùng làm B-roll, popup, lớp phủ) – ghi giấy phép + nguồn vào _credits.json.

Nguồn (không cần khóa): iconify (hơn 200k icon SVG, giấy phép theo từng bộ), openverse (ảnh CC/CC0 từ nhiều nguồn), wikimedia (Wikimedia Commons).
Nguồn cần khóa MIỄN PHÍ do người dùng tự đặt trong Terminal (không dán vào chat):
   export PIXABAY_API_KEY="…"   # https://pixabay.com/api/docs/  (ảnh, minh họa, vector, video; Pixabay Content License: dùng thương mại, không bắt buộc ghi nguồn)
   export PEXELS_API_KEY="…"    # https://www.pexels.com/api/    (ảnh + video; Pexels License)

Dùng (chạy ở thư mục gốc dự án):
  .venv/bin/python -I scripts/asset_search.py search iconify "hair" [--prefix mdi] [--n 12]
  .venv/bin/python -I scripts/asset_search.py search openverse "stress office worker" [--n 10]
  .venv/bin/python -I scripts/asset_search.py search pixabay "hair loss scalp" --type photo|illustration|vector|video [--n 12] [--orientation vertical]
  .venv/bin/python -I scripts/asset_search.py get iconify "mdi:hair-dryer" --out Projects/Brand/Videos/example --color "#1E90FF" [--size 512]
  .venv/bin/python -I scripts/asset_search.py get openverse "<query>" --pick 1,3 --out Projects/…/Broll        # tải kết quả số 1 và 3 của lần tìm đó
  .venv/bin/python -I scripts/asset_search.py credits Projects/…/Broll                                       # in bảng nguồn/ giấy phép
Mỗi lệnh search in danh sách đánh số (tiêu đề, kích thước, giấy phép, tác giả, link); `get` tải đúng mục được chọn, đặt tên an toàn,
ghi <out>/_credits.json (nguồn, link trang gốc, tác giả, giấy phép, ngày tải) và cảnh báo giấy phép không cho dùng thương mại/ sửa đổi.
Không tải gì nếu người dùng chưa gọi `get`. Chỉ nhận ảnh/ svg/ video (kiểm Content-Type), giới hạn 60 MB mỗi file.
"""
import argparse, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

UA = "AgentVideo/1.0 (video editing assistant)"
MAXB = 60 * 1024 * 1024
OKTYPE = ("image/", "video/", "application/octet-stream")


def http_json(url, headers=None, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf8"))
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} từ {urllib.parse.urlparse(url).netloc}: {e.read()[:300].decode('utf8', 'replace')}")
    except Exception as e:
        sys.exit(f"Lỗi mạng ({urllib.parse.urlparse(url).netloc}): {e}")


def safe_name(s, ext):
    s = re.sub(r"\.{2,}", "_", s)
    s = re.sub(r"[^A-Za-z0-9._-]+", "_", s).strip("._")[:70] or "asset"
    return s + ext


def download(url, dest, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=120) as r:
        ctype = r.headers.get("Content-Type", "").lower()
        if not ctype.startswith(OKTYPE):
            sys.exit(f"Bỏ qua: Content-Type lạ ({ctype}) – chỉ nhận ảnh/ svg/ video.")
        size = 0
        with open(dest, "wb") as f:
            while True:
                b = r.read(1 << 16)
                if not b: break
                size += len(b)
                if size > MAXB:
                    f.close(); os.remove(dest); sys.exit("Bỏ qua: file quá 60 MB.")
                f.write(b)
    return size


# ── mỗi nguồn trả về danh sách dict: id,title,url(tải),page,author,license,commercial(bool|None),w,h,kind,preview,ext ──
def s_iconify(q, a):
    params = {"query": q, "limit": a.n}
    if a.prefix: params["prefix"] = a.prefix
    j = http_json("https://api.iconify.design/search?" + urllib.parse.urlencode(params))
    icons = j.get("icons", [])[: a.n]
    prefixes = sorted({i.split(":")[0] for i in icons})
    lic = {}
    if prefixes:
        c = http_json("https://api.iconify.design/collections?prefixes=" + ",".join(prefixes))
        for p, info in c.items():
            L = (info.get("license") or {})
            lic[p] = (L.get("title", "?"), L.get("spdx", ""), info.get("author", {}).get("name", "?"), info.get("name", p))
    out = []
    for i in icons:
        p, n = i.split(":", 1)
        t, spdx, author, cname = lic.get(p, ("?", "", "?", p))
        out.append(dict(id=i, title=i, url=f"https://api.iconify.design/{p}/{n}.svg", page=f"https://icon-sets.iconify.design/{p}/{n}/", author=f"{author} ({cname})",
                        license=t, commercial=None if spdx == "" else True, w=None, h=None, kind="icon", ext=".svg", spdx=spdx))
    return out


def s_openverse(q, a):
    params = {"q": q, "page_size": a.n, "license_type": "commercial,modification", "mature": "false"}
    if a.orientation == "vertical": params["aspect_ratio"] = "tall"
    j = http_json("https://api.openverse.org/v1/images/?" + urllib.parse.urlencode(params))
    out = []
    for r in j.get("results", []):
        out.append(dict(id=r["id"], title=r.get("title") or "untitled", url=r.get("url"), page=r.get("foreign_landing_url"), author=r.get("creator") or "?",
                        license=f"{r.get('license','?').upper()} {r.get('license_version','')}".strip(), commercial=True, w=r.get("width"), h=r.get("height"), kind="photo",
                        ext=os.path.splitext(urllib.parse.urlparse(r.get("url") or "").path)[1] or ".jpg", attribution=r.get("attribution"), source=r.get("source")))
    return out


def s_wikimedia(q, a):
    params = {"action": "query", "format": "json", "generator": "search", "gsrsearch": f"filetype:bitmap {q}", "gsrnamespace": 6, "gsrlimit": a.n,
              "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime", "iiurlwidth": 1600}
    j = http_json("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params))
    out = []
    for p in sorted((j.get("query", {}).get("pages", {})).values(), key=lambda x: x.get("index", 0)):
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lic = md.get("LicenseShortName", {}).get("value", "?")
        author = re.sub("<[^>]+>", "", md.get("Artist", {}).get("value", "?"))
        url = ii.get("thumburl") or ii.get("url")
        out.append(dict(id=str(p.get("pageid")), title=p.get("title", "").replace("File:", ""), url=url, page=ii.get("descriptionurl"), author=author, license=lic,
                        commercial=None if lic == "?" else (not re.search(r"NC|ND|fair", lic, re.I)), w=ii.get("width"), h=ii.get("height"), kind="photo",
                        ext=os.path.splitext(urllib.parse.urlparse(url or "").path)[1] or ".jpg"))
    return out


def s_pixabay(q, a):
    key = os.environ.get("PIXABAY_API_KEY") or sys.exit("Thiếu PIXABAY_API_KEY (tự export trong Terminal; khóa miễn phí tại https://pixabay.com/api/docs/).")
    base = "https://pixabay.com/api/videos/" if a.type == "video" else "https://pixabay.com/api/"
    params = {"key": key, "q": q, "per_page": max(3, a.n), "safesearch": "true", "lang": "en"}
    if a.type != "video":
        params["image_type"] = a.type if a.type in ("photo", "illustration", "vector") else "all"
        if a.orientation: params["orientation"] = a.orientation
    j = http_json(base + "?" + urllib.parse.urlencode(params))
    out = []
    for h in j.get("hits", [])[: a.n]:
        if a.type == "video":
            v = h["videos"]; best = v.get("large") or v.get("medium") or v.get("small")
            out.append(dict(id=str(h["id"]), title=h.get("tags", ""), url=best["url"], page=h.get("pageURL"), author=h.get("user", "?"), license="Pixabay Content License", commercial=True,
                            w=best.get("width"), h=best.get("height"), kind="video", ext=".mp4", duration=h.get("duration")))
        else:
            url = h.get("largeImageURL") or h.get("webformatURL")
            out.append(dict(id=str(h["id"]), title=h.get("tags", ""), url=url, page=h.get("pageURL"), author=h.get("user", "?"), license="Pixabay Content License", commercial=True,
                            w=h.get("imageWidth"), h=h.get("imageHeight"), kind=a.type, ext=os.path.splitext(urllib.parse.urlparse(url).path)[1] or ".jpg"))
    return out


def s_pexels(q, a):
    key = os.environ.get("PEXELS_API_KEY") or sys.exit("Thiếu PEXELS_API_KEY (tự export trong Terminal; khóa miễn phí tại https://www.pexels.com/api/).")
    hdr = {"Authorization": key}
    out = []
    if a.type == "video":
        params = {"query": q, "per_page": a.n}
        if a.orientation: params["orientation"] = "portrait" if a.orientation == "vertical" else "landscape"
        j = http_json("https://api.pexels.com/videos/search?" + urllib.parse.urlencode(params), hdr)
        for v in j.get("videos", []):
            files = sorted([f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4"], key=lambda f: -(f.get("width") or 0))
            f = next((x for x in files if (x.get("width") or 0) <= 2160), files[0] if files else None)
            if f: out.append(dict(id=str(v["id"]), title=v.get("url", "").rstrip("/").split("/")[-1], url=f["link"], page=v.get("url"), author=v.get("user", {}).get("name", "?"),
                                  license="Pexels License", commercial=True, w=f.get("width"), h=f.get("height"), kind="video", ext=".mp4", duration=v.get("duration")))
    else:
        params = {"query": q, "per_page": a.n}
        if a.orientation: params["orientation"] = "portrait" if a.orientation == "vertical" else "landscape"
        j = http_json("https://api.pexels.com/v1/search?" + urllib.parse.urlencode(params), hdr)
        for p in j.get("photos", []):
            src = p.get("src", {})
            out.append(dict(id=str(p["id"]), title=p.get("alt") or "photo", url=src.get("large2x") or src.get("original"), page=p.get("url"), author=p.get("photographer", "?"),
                            license="Pexels License", commercial=True, w=p.get("width"), h=p.get("height"), kind="photo", ext=".jpg"))
    return out


PROVIDERS = {"iconify": s_iconify, "openverse": s_openverse, "wikimedia": s_wikimedia, "pixabay": s_pixabay, "pexels": s_pexels}
CACHE = Path(os.environ.get("TMPDIR", "/tmp")) / "asset_search_last.json"


def needs_credit(it):
    return bool(re.search(r"\bBY\b|CC BY|BY-", it.get("license", ""), re.I)) and "CC0" not in it.get("license", "")


def show(items):
    for i, it in enumerate(items, 1):
        size = f"{it['w']}x{it['h']}" if it.get("w") else "-"
        warn = "" if it.get("commercial") in (True, None) else "  ⚠ KHÔNG chắc dùng thương mại/ sửa đổi"
        if needs_credit(it): warn += "  ✎ cần GHI NGUỒN" + (" + chia sẻ tương tự" if re.search(r"SA", it["license"]) else "")
        print(f"{i:2d}. [{it['kind']}] {it['title'][:60]} | {size} | {it['license']} | {str(it['author'])[:40]}{warn}\n      {it['page']}")


def cmd_search(a):
    items = PROVIDERS[a.provider](a.query, a)
    CACHE.write_text(json.dumps({"provider": a.provider, "query": a.query, "items": items}, ensure_ascii=False))
    if not items: print("Không có kết quả."); return
    show(items)
    print("\nTải bằng: get", a.provider, f'"{a.query}"', "--pick N[,M] --out <thư mục>")


def record(outdir, it, provider, fname):
    p = Path(outdir) / "_credits.json"
    data = json.loads(p.read_text()) if p.exists() else []
    data.append({"file": fname, "provider": provider, "title": it["title"], "author": it["author"], "license": it["license"], "page": it["page"], "source_url": it["url"],
                 "downloaded": time.strftime("%Y-%m-%d"), "attribution_required": needs_credit(it), **({"attribution": it["attribution"]} if it.get("attribution") else {})})
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1))


def cmd_get(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.provider == "iconify" and ":" in a.query and not a.pick:       # tải thẳng theo mã icon prefix:name
        items = [i for i in s_iconify(a.query.split(":")[1].replace("-", " "), argparse.Namespace(n=60, prefix=a.query.split(":")[0])) if i["id"] == a.query]
        if not items: sys.exit("Không thấy icon " + a.query)
        picks = [items[0]]
    else:
        last = json.loads(CACHE.read_text()) if CACHE.exists() else {}
        if last.get("provider") != a.provider or last.get("query") != a.query:
            a.n = max(a.n, 20); items = PROVIDERS[a.provider](a.query, a)
        else:
            items = last["items"]
        idx = [int(x) for x in (a.pick or "1").split(",")]
        picks = [items[i - 1] for i in idx if 1 <= i <= len(items)]
    for it in picks:
        url = it["url"]
        if a.provider == "iconify":
            q = {"height": a.size}
            if a.color: q["color"] = a.color
            url += "?" + urllib.parse.urlencode(q)
            ext = ".svg"
        else:
            ext = it.get("ext") or ".jpg"
        fname = safe_name(f"{a.provider}_{it['title']}_{it['id']}", ext)
        if it.get("commercial") is False:
            print(f"⚠ Bỏ qua {it['title']}: giấy phép {it['license']} không rõ/không cho dùng thương mại."); continue
        size = download(url, out / fname)
        record(out, it, a.provider, fname)
        print(f"Đã tải {fname} ({size/1024:.0f} KB) | {it['license']} | {it['author']}" + ("  ✎ CẦN GHI NGUỒN trong mô tả/ cuối video" if needs_credit(it) else ""))
    print("Nguồn/ giấy phép ghi ở", out / "_credits.json")


def cmd_credits(a):
    p = Path(a.dir) / "_credits.json"
    if not p.exists(): sys.exit("Chưa có _credits.json trong " + a.dir)
    for c in json.loads(p.read_text()):
        print(f"{c['file']} | {c['provider']} | {c['license']} | {c['author']} | {c['page']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("search", "get"):
        s = sp.add_parser(name); s.add_argument("provider", choices=list(PROVIDERS)); s.add_argument("query")
        s.add_argument("--n", type=int, default=12); s.add_argument("--prefix"); s.add_argument("--type", default="photo", choices=["photo", "illustration", "vector", "video"])
        s.add_argument("--orientation", choices=["vertical", "horizontal"])
        if name == "get":
            s.add_argument("--pick"); s.add_argument("--out", required=True); s.add_argument("--color"); s.add_argument("--size", type=int, default=512)
            s.set_defaults(fn=cmd_get)
        else:
            s.set_defaults(fn=cmd_search)
    c = sp.add_parser("credits"); c.add_argument("dir"); c.set_defaults(fn=cmd_credits)
    a = ap.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()

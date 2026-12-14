#!/usr/bin/env python
"""Text-to-speech Vbee (lồng tiếng / đọc lời bình tiếng Việt) cho Agent Video.

Khóa do NGƯỜI DÙNG tự đặt trong Terminal (không dán vào chat, không ghi vào file):
    export VBEE_APP_ID="<app id lấy ở https://studio.vbee.vn/apps → Tích hợp API → Tạo ứng dụng>"
    export VBEE_TOKEN="<token JWT của ứng dụng đó>"
(tùy chọn) export VBEE_WEBHOOK_URL="https://..."   # chỉ cần cho chế độ --async dài >300 ký tự nếu bạn có webhook thật

Dùng (chạy ở thư mục gốc dự án):
  .venv/bin/python -I scripts/vbee_tts.py voices [--lang vi-VN] [--gender female|male] [--owner VBEE]
  .venv/bin/python -I scripts/vbee_tts.py speak --voice hn_female_ngochuyen_full_48k-fhg --text "Xin chào…" --out Work/voice.wav
  .venv/bin/python -I scripts/vbee_tts.py speak --voice <mã> --file loi_binh.txt --out Projects/…/Work/voice_vbee.wav --speed 1.0 --gap 0.35 [--norm]
  .venv/bin/python -I scripts/vbee_tts.py speak … --dry-run        # chỉ in kế hoạch cắt đoạn, KHÔNG gọi mạng, KHÔNG cần khóa

Cách hoạt động (API mới https://api.vbee.vn/v1/tts, tài liệu https://api-docs.vbee.vn):
  • Mặc định "đồng bộ": mỗi lần ≤ 300 ký tự → script tự cắt lời thành các câu ≤ 280 ký tự (ưu tiên cuối câu . ? ! xuống dòng, rồi ; ,),
    gọi từng đoạn (mode=sync, trả MP3/WAV nhị phân), đổi sang WAV 48 kHz mono, ghép với khoảng nghỉ --gap giây, ghi <out>.chunks.json
    (mỗi đoạn: văn bản, mốc bắt đầu/kết thúc theo giây) để làm phụ đề khớp tiếng.
  • --async: gửi cả văn bản (≤ 100.000 ký tự) mode=async, rồi hỏi GET /v1/tts/requests/{requestId} đến khi COMPLETED và tải audioLink.
    Tài liệu bắt buộc có webhookUrl; script đặt VBEE_WEBHOOK_URL (mặc định một URL giả) và chỉ dùng cách hỏi kết quả, không nhận webhook.
  • Realtime chỉ hỗ trợ một số giọng (HN Ngọc Huyền, SG Tường Vy, HN Mai Phương, SG Lan Trinh, SG Thảo Trinh); giọng khác dùng --async.
LƯU Ý: script viết theo tài liệu công khai nhưng CHƯA chạy thật với khóa (cần khóa của người dùng). Lỗi API in ra nguyên văn (không in token).
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time, wave
import urllib.error, urllib.parse, urllib.request

API = "https://api.vbee.vn/v1/tts"
VOICES_API = "https://vbee.vn/api/public/v1/voices"
FF = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
MAX_SYNC = 300
CHUNK = 280


def creds():
    app, tok = os.environ.get("VBEE_APP_ID"), os.environ.get("VBEE_TOKEN")
    if not app or not tok:
        sys.exit("Thiếu VBEE_APP_ID / VBEE_TOKEN. Tự đặt trong Terminal bằng export (xem đầu file), đừng dán khóa vào chat.")
    return app, tok


def headers(app, tok, json_body=True):
    h = {"Authorization": f"Bearer {tok}", "App-Id": app}
    if json_body: h["Content-Type"] = "application/json"
    return h


def http(method, url, hdr, body=None, timeout=120):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=hdr, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(), r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers.get("Content-Type", "")


def split_text(text, limit=CHUNK):
    """Cắt lời thành đoạn ≤ limit ký tự, ưu tiên ranh giới câu; không cắt giữa từ."""
    text = re.sub(r"[ \t]+", " ", text.replace("\r", "")).strip()
    sents = [s.strip() for s in re.split(r"(?<=[.!?…])\s+|\n+", text) if s.strip()]
    out, cur = [], ""
    for s in sents:
        if len(s) > limit:                                   # câu quá dài: cắt tiếp theo ; , rồi theo từ
            parts = re.split(r"(?<=[;,])\s+", s)
            buf = ""
            for p in parts:
                while len(p) > limit:
                    cut = p.rfind(" ", 0, limit)
                    cut = cut if cut > 0 else limit
                    if buf: out.append(buf); buf = ""
                    out.append(p[:cut].strip()); p = p[cut:].strip()
                if len(buf) + len(p) + 1 <= limit: buf = (buf + " " + p).strip()
                else:
                    if buf: out.append(buf)
                    buf = p
            if buf: out.append(buf)
            continue
        out.append(s)
    # mỗi CÂU một đoạn (để có mốc phụ đề theo câu); gộp các câu rất ngắn (<25 ký tự) vào câu liền sau nếu không vượt giới hạn
    merged = []
    for s in out:
        if merged and len(merged[-1]) < 25 and len(merged[-1]) + 1 + len(s) <= limit:
            merged[-1] = merged[-1] + " " + s
        else:
            merged.append(s)
    return merged


def to_wav48(src, dst):
    r = subprocess.run([FF, "-y", "-loglevel", "error", "-i", src, "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", dst], capture_output=True, text=True)
    if r.returncode: sys.exit("ffmpeg lỗi: " + r.stderr[-400:])


def wav_len(path):
    with wave.open(path) as w: return w.getnframes() / w.getframerate()


def concat_wavs(paths, gap, dst):
    sr = 48000
    with wave.open(dst, "wb") as out:
        out.setnchannels(1); out.setsampwidth(2); out.setframerate(sr)
        for i, p in enumerate(paths):
            with wave.open(p) as w: out.writeframes(w.readframes(w.getnframes()))
            if i < len(paths) - 1 and gap > 0: out.writeframes(b"\x00\x00" * int(sr * gap))


def sync_one(app, tok, text, a):
    body = {"text": text, "mode": "sync", "voiceCode": a.voice, "outputFormat": "mp3", "bitrate": 128, "speed": a.speed}
    code, data, ctype = http("POST", API, headers(app, tok), body)
    if code != 200 or "json" in ctype.lower():
        sys.exit(f"Vbee lỗi HTTP {code}: {data[:400].decode('utf8', 'replace')}")
    return data


def cmd_speak(a):
    text = open(a.file, encoding="utf8").read() if a.file else a.text
    if not text or not text.strip(): sys.exit("Thiếu --text hoặc --file")
    out = a.out
    if a.async_mode:
        plan = [text.strip()]
    else:
        plan = split_text(text)
    chars = sum(len(p) for p in plan)
    print(f"{len(plan)} đoạn, {chars} ký tự, giọng {a.voice}, tốc độ {a.speed}, chế độ {'async' if a.async_mode else 'sync'}")
    for i, p in enumerate(plan, 1): print(f"  {i:2d} ({len(p):3d}) {p[:90]}{'…' if len(p) > 90 else ''}")
    if a.dry_run: return
    app, tok = creds()
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="vbee_")
    try:
        wavs, meta = [], []
        if a.async_mode:
            body = {"text": plan[0], "mode": "async", "voiceCode": a.voice, "outputFormat": "mp3", "bitrate": 128, "speed": a.speed,
                    "webhookUrl": os.environ.get("VBEE_WEBHOOK_URL", "https://example.com/vbee-callback")}
            code, data, _ = http("POST", API, headers(app, tok), body)
            j = json.loads(data or b"{}")
            if code != 200 or "requestId" not in j: sys.exit(f"Vbee lỗi HTTP {code}: {data[:400].decode('utf8', 'replace')}")
            rid = j["requestId"]; print("requestId", rid)
            for _ in range(int(a.timeout / 3)):
                time.sleep(3)
                code, data, _ = http("GET", f"{API}/requests/{rid}", headers(app, tok, False))
                j = json.loads(data or b"{}")
                st = str(j.get("status", ""))
                print("  trạng thái", st)
                if st.upper() in ("COMPLETED", "SUCCESS") and j.get("audioLink"):
                    mp3 = os.path.join(tmp, "a.mp3")
                    with urllib.request.urlopen(j["audioLink"], timeout=120) as r, open(mp3, "wb") as f: shutil.copyfileobj(r, f)
                    w = os.path.join(tmp, "a.wav"); to_wav48(mp3, w); wavs.append(w); meta.append(plan[0])
                    break
                if st.upper() in ("FAILED", "FAILURE", "ERROR"): sys.exit("Vbee xử lý thất bại: " + json.dumps(j, ensure_ascii=False)[:400])
            else:
                sys.exit("Hết thời gian chờ Vbee (tăng --timeout).")
        else:
            for i, t in enumerate(plan):
                mp3 = os.path.join(tmp, f"{i:03d}.mp3")
                open(mp3, "wb").write(sync_one(app, tok, t, a))
                w = os.path.join(tmp, f"{i:03d}.wav"); to_wav48(mp3, w); wavs.append(w); meta.append(t)
                print(f"  đã tạo đoạn {i+1}/{len(plan)} ({wav_len(w):.2f}s)", flush=True)
        raw = os.path.join(tmp, "all.wav")
        concat_wavs(wavs, a.gap, raw)
        if a.norm:   # chuẩn hóa ~-15.4 LUFS như giọng thật của Brand (stereo dual-mono cho Remotion)
            r = subprocess.run([FF, "-y", "-loglevel", "error", "-i", raw, "-af", "loudnorm=I=-15.4:TP=-5:LRA=7,pan=stereo|c0=c0|c1=c0", "-ar", "48000", out], capture_output=True, text=True)
            if r.returncode: sys.exit("ffmpeg lỗi: " + r.stderr[-400:])
        else:
            shutil.copy(raw, out)
        t0, chunks = 0.0, []
        for t, w in zip(meta, wavs):
            d = wav_len(w); chunks.append({"text": t, "start": round(t0, 3), "end": round(t0 + d, 3)}); t0 += d + a.gap
        json.dump({"voice": a.voice, "speed": a.speed, "gap": a.gap, "chunks": chunks}, open(out + ".chunks.json", "w"), ensure_ascii=False, indent=1)
        print(f"Xong: {out} ({wav_len(out):.1f}s) + {out}.chunks.json")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def cmd_voices(a):
    app, tok = creds()
    q = {"voiceOwnership": a.owner, "languageCode": a.lang, "limit": a.limit}
    if a.gender: q["gender"] = a.gender
    code, data, _ = http("GET", VOICES_API + "?" + urllib.parse.urlencode(q), headers(app, tok, False))
    if code != 200: sys.exit(f"Vbee lỗi HTTP {code}: {data[:400].decode('utf8', 'replace')}")
    j = json.loads(data)
    items = j.get("result", {}).get("voices") or j.get("voices") or j.get("result") or j.get("data") or []
    if isinstance(items, dict): items = items.get("voices", [])
    for v in items:
        print(f"{v.get('code','?'):46s} {v.get('name','?'):22s} {v.get('gender','?'):7s} x{v.get('credit_factor', v.get('creditFactor','?'))}  {v.get('demo','')}")
    if not items: print(json.dumps(j, ensure_ascii=False)[:600])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("speak"); s.set_defaults(fn=cmd_speak)
    s.add_argument("--voice", required=True, help="mã giọng, vd hn_female_ngochuyen_full_48k-fhg (xem lệnh voices)")
    s.add_argument("--text"); s.add_argument("--file"); s.add_argument("--out", required=True)
    s.add_argument("--speed", type=float, default=1.0, help="0.25–1.9 (mặc định 1.0)")
    s.add_argument("--gap", type=float, default=0.3, help="khoảng nghỉ giữa các câu khi ghép (giây)")
    s.add_argument("--norm", action="store_true", help="chuẩn hóa -15.4 LUFS, đỉnh -5 dBFS, dual-mono (như giọng Brand)")
    s.add_argument("--async", dest="async_mode", action="store_true", help="văn bản dài/giọng không hỗ trợ realtime")
    s.add_argument("--timeout", type=int, default=300)
    s.add_argument("--dry-run", action="store_true")
    v = sp.add_parser("voices"); v.set_defaults(fn=cmd_voices)
    v.add_argument("--lang", default="vi-VN"); v.add_argument("--gender", choices=["male", "female"]); v.add_argument("--owner", default="VBEE"); v.add_argument("--limit", type=int, default=100)
    a = ap.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()

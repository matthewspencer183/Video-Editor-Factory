#!/usr/bin/env python3
"""Video Editor Factory - local server (stdlib only, no pip needed).
Serves the UI from ./app and runs the real tools: yt-dlp, ffmpeg, whisper-cli, Remotion, LLM APIs.
Everything runs on the user's machine. Keys are stored in ~/.videofactory/config.json (chmod 600)."""
import json, os, re, shutil, subprocess, sys, threading, time, uuid, urllib.request, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP = ROOT / "app"
HOME = Path(os.environ.get("VF_HOME", Path.home() / ".videofactory"))
WS = Path(os.environ.get("VF_WORKSPACE", Path.home() / "VideoFactory"))
for d in (HOME, WS / "in", WS / "out", WS / "work"):
    d.mkdir(parents=True, exist_ok=True)
CFG = HOME / "config.json"
VERSION = (ROOT / "VERSION").read_text().strip() if (ROOT / "VERSION").exists() else "0.1.0"
JOBS = {}
LOCK = threading.Lock()


def which(n):
    p = shutil.which(n)
    if p:
        return p
    for d in ("/opt/homebrew/bin", "/usr/local/bin", "/opt/homebrew/opt/ffmpeg-full/bin"):
        if (Path(d) / n).exists():
            return str(Path(d) / n)
    return None


FFMPEG = os.environ.get("FFMPEG") or which("ffmpeg")
FFPROBE = which("ffprobe")


def cfg():
    try:
        return json.loads(CFG.read_text())
    except Exception:
        return {}


def save_cfg(c):
    CFG.write_text(json.dumps(c, indent=2))
    try:
        os.chmod(CFG, 0o600)
    except Exception:
        pass


def whisper_model():
    for p in (os.environ.get("WHISPER_MODEL"), HOME / "models" / "ggml-small.bin",
              Path.home() / ".cache/whisper-cpp/ggml-small.bin"):
        if p and Path(p).exists():
            return str(p)
    return None


def doctor():
    def ver(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.strip().splitlines()[0][:60]
        except Exception:
            return ""
    t = {}
    t["ffmpeg"] = {"ok": bool(FFMPEG), "info": ver([FFMPEG, "-version"]) if FFMPEG else "", "need": True}
    t["yt-dlp"] = {"ok": bool(which("yt-dlp")), "info": ver(["yt-dlp", "--version"]) if which("yt-dlp") else "", "need": True}
    t["whisper-cli"] = {"ok": bool(which("whisper-cli")), "info": which("whisper-cli") or "", "need": True}
    t["whisper-model"] = {"ok": bool(whisper_model()), "info": whisper_model() or "", "need": True}
    t["node"] = {"ok": bool(which("node")), "info": ver(["node", "-v"]) if which("node") else "", "need": True}
    t["remotion"] = {"ok": (ROOT / "node_modules/.bin/remotion").exists(), "info": "node_modules", "need": True}
    bl = which("blender") or ("/Applications/Blender.app/Contents/MacOS/Blender" if Path("/Applications/Blender.app").exists() else None)
    t["blender"] = {"ok": bool(bl), "info": bl or "", "need": False}
    t["edge-tts"] = {"ok": subprocess.run([PY if "PY" in globals() else sys.executable, "-c", "import edge_tts"], capture_output=True).returncode == 0, "info": "giọng đọc Việt miễn phí", "need": True}
    t["libass"] = {"ok": bool(FFMPEG) and b"subtitles" in subprocess.run([FFMPEG, "-hide_banner", "-filters"], capture_output=True).stdout, "info": "burn captions", "need": True}
    return t


# ---------------- jobs ----------------
class Job:
    def __init__(self, kind):
        self.id = uuid.uuid4().hex[:10]
        self.kind, self.status, self.log, self.outputs, self.step = kind, "running", [], [], ""
        self.t0 = time.time()
        with LOCK:
            JOBS[self.id] = self

    def say(self, s):
        self.log.append(s.rstrip()[-400:])
        self.log = self.log[-200:]

    def json(self):
        return {"id": self.id, "kind": self.kind, "status": self.status, "step": self.step,
                "log": self.log[-30:], "outputs": self.outputs, "secs": round(time.time() - self.t0)}


def run(job, cmd, cwd=None):
    job.say("$ " + " ".join(str(c) for c in cmd)[:300])
    p = subprocess.Popen([str(c) for c in cmd], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    for line in p.stdout:
        if line.strip():
            job.say(line)
    p.wait()
    if p.returncode != 0:
        raise RuntimeError(f"lệnh lỗi (mã {p.returncode}): {Path(str(cmd[0])).name}")


def probe_dur(f):
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def has_audio(f):
    r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(f)], capture_output=True, text=True)
    return bool(r.stdout.strip())


def resolve(name):
    p = (WS / name).resolve()
    if WS.resolve() not in p.parents and p != WS.resolve():
        raise ValueError("đường dẫn ngoài workspace")
    return p


def spawn(kind, fn, *a):
    j = Job(kind)

    def w():
        try:
            fn(j, *a)
            j.status = "done"
        except Exception as e:
            j.say("LỖI: " + str(e))
            j.status = "error"
    threading.Thread(target=w, daemon=True).start()
    return j


# ---------------- tools ----------------
def t_download(j, url):
    if not re.match(r"^https?://", url):
        raise ValueError("link không hợp lệ")
    j.step = "Tải video"
    before = set((WS / "in").glob("*"))
    run(j, [which("yt-dlp"), "--no-playlist", "-f", "bv*[height<=1080]+ba/b", "--merge-output-format", "mp4",
            "-o", str(WS / "in" / "%(id)s.%(ext)s"), url])
    new = [p for p in (WS / "in").glob("*") if p not in before and p.suffix in (".mp4", ".mkv", ".webm")]
    if not new:
        new = sorted((WS / "in").glob("*.mp4"), key=lambda p: p.stat().st_mtime)[-1:]
    j.outputs = [str(new[-1].relative_to(WS))]


def srt_of(video, j, lang="auto"):
    wav = WS / "work" / (video.stem + ".wav")
    run(j, [FFMPEG, "-y", "-i", video, "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", wav])
    base = WS / "work" / video.stem
    run(j, [which("whisper-cli"), "-m", whisper_model(), "-l", lang, "-osrt", "-of", base, "-f", wav])
    return Path(str(base) + ".srt")


def t_transcribe(j, rel, lang):
    v = resolve(rel)
    j.step = "Phiên âm Whisper"
    s = srt_of(v, j, lang)
    out = WS / "out" / (v.stem + ".srt")
    shutil.copy(s, out)
    j.outputs = [str(out.relative_to(WS))]
    j.say(out.read_text(errors="replace")[:600])


def keep_segments(v, j, noise_db, min_sil, pad=0.12):
    r = subprocess.run([FFMPEG, "-i", v, "-af", f"silencedetect=noise={noise_db}dB:d={min_sil}", "-f", "null", "-"], capture_output=True, text=True)
    sil, st = [], None
    for l in r.stderr.splitlines():
        m = re.search(r"silence_start: ([\d.]+)", l)
        if m:
            st = float(m.group(1))
        m = re.search(r"silence_end: ([\d.]+)", l)
        if m and st is not None:
            sil.append((st, float(m.group(1))))
            st = None
    dur = probe_dur(v)
    keep, cur = [], 0.0
    for a, b in sil:
        if a - cur > 0.15:
            keep.append((max(0, cur - pad if keep else cur), min(dur, a + pad)))
        cur = b
    if dur - cur > 0.15:
        keep.append((max(0, cur - pad), dur))
    j.say(f"Phát hiện {len(sil)} đoạn lặng, giữ {len(keep)} đoạn")
    return keep or [(0, dur)]


def t_process(j, rel, o):
    """Source thật: cắt lặng, khử ồn, tăng sáng, làm mịn da, sắc nét, chuẩn âm lượng, burn phụ đề."""
    v = resolve(rel)
    audio = has_audio(v)
    cur = v
    if o.get("cut_silence") and audio:
        j.step = "Cắt đoạn lặng/thừa"
        keep = keep_segments(v, j, o.get("noise_db", -32), o.get("min_sil", 0.5))
        fc, n = [], len(keep)
        for i, (a, b) in enumerate(keep):
            fc.append(f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS[v{i}];[0:a]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS[a{i}]")
        fc.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]")
        nxt = WS / "work" / (v.stem + "_cut.mp4")
        run(j, [FFMPEG, "-y", "-i", cur, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-c:a", "aac", nxt])
        cur = nxt
    # video + audio filters
    vf = []
    if o.get("denoise"):
        vf.append("hqdn3d=3:2:4:3")
    if o.get("smooth"):
        vf.append("bilateral=sigmaS=4:sigmaR=0.12")
    if o.get("bright"):
        vf.append("eq=brightness=0.04:contrast=1.06:saturation=1.08")
    if o.get("sharp"):
        vf.append("unsharp=5:5:0.8:5:5:0.0")
    if o.get("burn_captions"):
        j.step = "Phiên âm để chèn phụ đề"
        s = srt_of(cur, j, o.get("lang", "auto"))
        style = "FontName=Arial,FontSize=14,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Alignment=2,MarginV=60"
        sp = str(s).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
        vf.append(f"subtitles='{sp}':force_style='{style}'")
    af = []
    if audio and o.get("audio_clean"):
        af += ["afftdn=nf=-28", "loudnorm=I=-16:TP=-1.5:LRA=11"]
    out = WS / "out" / (v.stem + "_edited.mp4")
    j.step = "Xuất video"
    cmd = [FFMPEG, "-y", "-i", cur]
    if vf:
        cmd += ["-vf", ",".join(vf)]
    if af:
        cmd += ["-af", ",".join(af)]
    cmd += ["-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p"]
    cmd += ["-c:a", "aac", "-b:a", "160k"] if audio else ["-an"]
    cmd += ["-movflags", "+faststart", out]
    run(j, cmd)
    j.outputs = [str(out.relative_to(WS))]
    j.say(f"Xong: {out.name}, {probe_dur(out):.1f}s")


def t_render(j, comp, props):
    j.step = "Remotion render"
    rem = ROOT / "node_modules/.bin/remotion"
    if not rem.exists():
        raise RuntimeError("Chưa cài Remotion: chạy ./install.sh")
    out = WS / "out" / f"{comp}_{int(time.time())}.mp4"
    cmd = [rem, "render", "src/index.ts", comp, out, "--props=" + json.dumps(props)]
    run(j, cmd, cwd=ROOT)
    j.outputs = [str(out.relative_to(WS))]


def t_blender(j, script):
    bl = which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
    j.step = "Blender"
    out = WS / "out" / f"blender_{int(time.time())}.png"
    py = WS / "work" / "scene.py"
    py.write_text(script or (
        "import bpy\nbpy.ops.wm.read_factory_settings(use_empty=False)\n"
        "s=bpy.context.scene\ns.render.resolution_x=1080\ns.render.resolution_y=1920\n"
        "s.render.engine='BLENDER_EEVEE'\n" f"s.render.filepath=r'{out}'\n" "bpy.ops.render.render(write_still=True)\n"))
    run(j, [bl, "-b", "--python", py])
    j.outputs = [str(out.relative_to(WS))]


def llm(prompt, system=""):
    c = cfg()
    prov = c.get("provider", "")
    key = c.get("keys", {}).get(prov, "")
    model = c.get("model", "")
    if not prov:
        raise RuntimeError("Chưa chọn model: vào Cổng Model rồi Kết nối để dán khoá API")
    if prov != "ollama" and not key:
        raise RuntimeError(f"Chưa có khoá API cho {prov}: vào Kết nối để dán khoá")
    def post(url, body, headers):
        req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
        return json.loads(urllib.request.urlopen(req, timeout=120).read())
    if prov == "anthropic":
        r = post("https://api.anthropic.com/v1/messages", {"model": model or "claude-sonnet-5-5", "max_tokens": 2000, "system": system,
                 "messages": [{"role": "user", "content": prompt}]}, {"x-api-key": key, "anthropic-version": "2023-06-01"})
        return r["content"][0]["text"]
    if prov in ("openai", "openrouter", "groq", "deepseek"):
        base = {"openai": "https://api.openai.com/v1", "openrouter": "https://openrouter.ai/api/v1",
                "groq": "https://api.groq.com/openai/v1", "deepseek": "https://api.deepseek.com/v1"}[prov]
        r = post(base + "/chat/completions", {"model": model or "gpt-4o-mini", "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]},
                 {"Authorization": "Bearer " + key})
        return r["choices"][0]["message"]["content"]
    if prov == "gemini":
        m = model or "gemini-2.0-flash"
        r = post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={key}", {"contents": [{"parts": [{"text": system + "\n\n" + prompt}]}]}, {})
        return r["candidates"][0]["content"]["parts"][0]["text"]
    if prov == "ollama":
        r = post(c.get("ollama_url", "http://127.0.0.1:11434") + "/api/chat", {"model": model or "llama3.1", "stream": False,
                 "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}, {})
        return r["message"]["content"]
    raise RuntimeError("Chưa chọn model: vào Cổng Model, chọn nhà cung cấp và dán khoá")



# ---------------- mở rộng v0.2 ----------------
PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable
KV = HOME / "kv"; KV.mkdir(exist_ok=True)
SKILLS_EXT = HOME / "skills"; SKILLS_EXT.mkdir(exist_ok=True)
KNOWN_FONTS = ["Arial", "Helvetica", "Impact", "Georgia", "Verdana"]


def kv_path(k):
    return KV / (re.sub(r"[^\w\-]", "_", k) + ".json")


def info(rel):
    f = resolve(rel)
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate:format=duration,size,bit_rate", "-of", "json", str(f)], capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    v = next((x for x in d.get("streams", []) if x["codec_type"] == "video"), {})
    a = next((x for x in d.get("streams", []) if x["codec_type"] == "audio"), {})
    fr = v.get("r_frame_rate", "0/1").split("/")
    return {"duration": float(d.get("format", {}).get("duration", 0)), "size": int(d.get("format", {}).get("size", 0)),
            "width": v.get("width"), "height": v.get("height"), "fps": round(int(fr[0]) / max(1, int(fr[1])), 2) if v else 0,
            "vcodec": v.get("codec_name"), "acodec": a.get("codec_name"), "has_audio": bool(a)}


def frames(rel, n):
    f = resolve(rel); dur = probe_dur(f); out = []
    d = WS / "out" / "frames"; d.mkdir(exist_ok=True)
    for i in range(n):
        t = dur * (i + 0.5) / n
        o = d / f"{f.stem}_{i+1:02d}.jpg"
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(f), "-frames:v", "1", "-vf", "scale=360:-2", str(o)])
        out.append({"t": round(t, 1), "path": str(o.relative_to(WS))})
    return out


VOICES = {"edge": [("vi-VN-HoaiMyNeural", "Hoài My (nữ, Việt)"), ("vi-VN-NamMinhNeural", "Nam Minh (nam, Việt)"), ("en-US-AriaNeural", "Aria (nữ, Anh)"), ("en-US-GuyNeural", "Guy (nam, Anh)"), ("zh-CN-XiaoxiaoNeural", "Xiaoxiao (nữ, Trung)")]}


def t_tts(j, text, engine, voice, rate):
    j.step = "Tạo giọng đọc"
    out = WS / "out" / f"voice_{int(time.time())}.mp3"
    if engine == "edge":
        run(j, [PY, "-m", "edge_tts", "--voice", voice or "vi-VN-HoaiMyNeural", f"--rate={rate or '+0%'}", "--text", text, "--write-media", out])
    elif engine == "say":
        aiff = WS / "work" / "say.aiff"
        run(j, ["say", "-v", voice or "Linh", "-o", aiff, text])
        run(j, [FFMPEG, "-y", "-i", aiff, out])
    elif engine == "openai":
        key = cfg().get("keys", {}).get("openai", "")
        if not key:
            raise RuntimeError("Chưa có khoá OpenAI (Kết nối)")
        req = urllib.request.Request("https://api.openai.com/v1/audio/speech", json.dumps({"model": "gpt-4o-mini-tts", "voice": voice or "alloy", "input": text}).encode(),
                                     {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        out.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    else:
        raise RuntimeError("engine không hỗ trợ")
    if not out.exists() or out.stat().st_size < 500:
        raise RuntimeError("không tạo được file giọng")
    j.outputs = [str(out.relative_to(WS))]
    j.say(f"Giọng dài {probe_dur(out):.1f}s")


def t_scenes(j, scenes, voice, fmt):
    """Hoạt hình code: danh sách cảnh -> Remotion SceneDeck -> mp4 (kèm giọng nếu có)."""
    j.step = "Remotion render"
    rem = ROOT / "node_modules/.bin/remotion"
    if not rem.exists():
        raise RuntimeError("Chưa cài Remotion: chạy ./install.sh")
    size = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080)}.get(fmt, (1080, 1920))
    raw = WS / "work" / f"scenes_{int(time.time())}.mp4"
    props = {"scenes": scenes, "w": size[0], "h": size[1]}
    run(j, [rem, "render", "src/index.ts", "SceneDeck", raw, "--props=" + json.dumps(props)], cwd=ROOT)
    out = WS / "out" / f"animation_{int(time.time())}.mp4"
    if voice:
        j.step = "Ghép giọng"
        run(j, [FFMPEG, "-y", "-i", raw, "-i", resolve(voice), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", out])
    else:
        shutil.copy(raw, out)
    j.outputs = [str(out.relative_to(WS))]


def t_assemble(j, o):
    """Đường dây thô: video chính + b-roll chèn theo mốc + giọng + nhạc nền (tự hạ khi có giọng)."""
    main = resolve(o["main"]); dur = probe_dur(main)
    ins = [FFMPEG, "-y", "-i", main]
    broll = [(resolve(b["file"]), float(b["at"]), float(b.get("len", 3))) for b in o.get("broll", []) if b.get("file")]
    for b in broll:
        ins += ["-i", b[0]]
    k = 1 + len(broll)
    voice = resolve(o["voice"]) if o.get("voice") else None
    music = resolve(o["music"]) if o.get("music") else None
    if voice:
        ins += ["-i", voice]; vi = k; k += 1
    if music:
        ins += ["-stream_loop", "-1", "-i", music]; mi = k; k += 1
    W, H = o.get("w", 1080), o.get("h", 1920)
    fc = [f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps=30[b0]"]
    last = "b0"
    for i, (f, at, ln) in enumerate(broll):
        fc.append(f"[{i+1}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps=30,trim=0:{ln},setpts=PTS-STARTPTS+{at}/TB[c{i}]")
        fc.append(f"[{last}][c{i}]overlay=enable='between(t,{at},{at+ln})':eof_action=pass[b{i+1}]")
        last = f"b{i+1}"
    aud = []
    if voice:
        fc.append(f"[{vi}:a]aresample=44100,volume=1.0[av]"); aud.append("av")
    elif has_audio(main):
        fc.append("[0:a]aresample=44100[av]"); aud.append("av")
    if music:
        vol = o.get("music_vol", 0.18)
        fc.append(f"[{mi}:a]aresample=44100,volume={vol}[am]"); aud.append("am")
    if len(aud) == 2:
        fc.append(f"[{aud[0]}][{aud[1]}]amix=inputs=2:duration=first:dropout_transition=2[aout]"); amap = "[aout]"
    elif aud:
        amap = f"[{aud[0]}]"
    else:
        amap = None
    out = WS / "out" / f"rough_{int(time.time())}.mp4"
    cmd = ins + ["-filter_complex", ";".join(fc), "-map", f"[{last}]"]
    if amap:
        cmd += ["-map", amap, "-c:a", "aac"]
    cmd += ["-t", f"{dur if not voice else max(dur, probe_dur(voice)):.2f}", "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    j.step = "Dựng đường dây thô"
    run(j, cmd)
    j.outputs = [str(out.relative_to(WS))]


def t_xfade(j, files, kind, dur):
    j.step = "Ghép + chuyển cảnh"
    fs = [resolve(f) for f in files]
    if len(fs) < 2:
        raise RuntimeError("Cần ít nhất 2 video")
    ds = [probe_dur(f) for f in fs]
    ins = []
    for f in fs:
        ins += ["-i", f]
    W, H = 1080, 1920
    fc = [f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps=30,format=yuv420p[v{i}]" for i in range(len(fs))]
    cur, off, acur = "v0", 0.0, None
    for i in range(1, len(fs)):
        off += ds[i - 1] - dur if i == 1 else ds[i - 1] - dur
        fc.append(f"[{cur}][v{i}]xfade=transition={kind}:duration={dur}:offset={off:.3f}[x{i}]"); cur = f"x{i}"
    aud = [i for i, f in enumerate(fs) if has_audio(f)]
    cmd = [FFMPEG, "-y"] + ins + ["-filter_complex", ";".join(fc), "-map", f"[{cur}]"]
    out = WS / "out" / f"joined_{int(time.time())}.mp4"
    cmd += ["-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p", out]
    run(j, cmd)
    j.outputs = [str(out.relative_to(WS))]


SFX = {"whoosh": "anoisesrc=d=0.6:c=pink:a=0.5,highpass=f=400,lowpass=f=6000,afade=t=in:d=0.25,afade=t=out:st=0.25:d=0.35",
       "pop": "sine=f=900:d=0.12,afade=t=out:st=0.03:d=0.09,volume=0.8",
       "ding": "sine=f=1760:d=0.9,afade=t=out:st=0.05:d=0.85,volume=0.6",
       "click": "anoisesrc=d=0.05:c=white:a=0.6,highpass=f=2000,afade=t=out:st=0.01:d=0.04",
       "impact": "sine=f=55:d=0.7,afade=t=out:st=0.05:d=0.65,volume=1.0"}


def t_sfx(j, name):
    out = WS / "out" / f"sfx_{name}.wav"
    run(j, [FFMPEG, "-y", "-f", "lavfi", "-i", SFX[name], "-ar", "44100", out])
    j.outputs = [str(out.relative_to(WS))]


def t_skill_import(j, repo):
    if not re.match(r"^[\w.\-]+/[\w.\-]+$", repo):
        raise ValueError("Nhập dạng chủ/repo, ví dụ anthropics/skills")
    dst = SKILLS_EXT / repo.replace("/", "__")
    if dst.exists():
        shutil.rmtree(dst)
    j.step = "git clone"
    run(j, ["git", "clone", "--depth", "1", f"https://github.com/{repo}.git", dst])
    n = len(list(dst.rglob("SKILL.md")))
    j.say(f"Tìm thấy {n} skill")
    if n == 0:
        shutil.rmtree(dst); raise RuntimeError("Repo này không có SKILL.md")


def list_skills():
    out = []
    for base, src in ((ROOT / "skills", "repo"), (SKILLS_EXT, "nhập")):
        for f in base.rglob("SKILL.md"):
            t = f.read_text(errors="replace")
            m = re.search(r"^name:\s*(.+)$", t, re.M); d = re.search(r"^description:\s*(.+)$", t, re.M)
            out.append({"name": (m.group(1).strip() if m else f.parent.name), "desc": (d.group(1).strip()[:220] if d else ""), "src": src,
                        "origin": f.relative_to(base).parts[0] if src == "nhập" else "Video-Editor-Factory", "path": str(f)})
    return out


def prompts_data():
    p = HOME / "prompts_cache.json"
    if p.exists():
        return json.loads(p.read_text())
    raise RuntimeError("Chưa có thư viện prompt: bấm 'Đồng bộ từ prompts.chat'")


def t_prompts_sync(j):
    import csv, io
    csv.field_size_limit(10**8)
    j.step = "Tải prompts.chat"
    raw = urllib.request.urlopen("https://raw.githubusercontent.com/f/prompts.chat/main/prompts.csv", timeout=60).read().decode("utf-8", "replace")
    rows = list(csv.DictReader(io.StringIO(raw)))
    kw = ("video", "script", "youtube", "tiktok", "storyboard", "screenwriter", "copywriter", "story", "caption", "hook", "social media", "content", "marketing", "advertis", "seo")
    keep = [{"act": r["act"], "prompt": r["prompt"], "contributor": r.get("contributor", "")} for r in rows if any(w in (r["act"] + " " + r["prompt"][:300]).lower() for w in kw)]
    (HOME / "prompts_cache.json").write_text(json.dumps({"source": "https://github.com/f/prompts.chat (prompts.csv)", "total": len(rows), "items": keep}, ensure_ascii=False))
    j.say(f"Đã lấy {len(keep)}/{len(rows)} prompt liên quan video/nội dung")


def t_install(j, tool):
    cmds = {"yt-dlp": ["brew", "install", "yt-dlp"], "ffmpeg": ["brew", "install", "ffmpeg"], "whisper-cpp": ["brew", "install", "whisper-cpp"],
            "blender": ["brew", "install", "--cask", "blender"], "node": ["brew", "install", "node"],
            "edge-tts": [PY if (ROOT / ".venv").exists() else sys.executable, "-m", "pip", "install", "edge-tts"],
            "remotion": ["npm", "install", "--no-audit", "--no-fund"]}
    if tool == "whisper-model":
        m = HOME / "models" / "ggml-small.bin"; m.parent.mkdir(exist_ok=True)
        run(j, ["curl", "-L", "--fail", "-o", m, "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin"])
    elif tool in cmds:
        if cmds[tool][0] == "brew" and not which("brew"):
            raise RuntimeError("Chưa có Homebrew (macOS). Chạy ./install.sh")
        run(j, cmds[tool], cwd=ROOT)
    else:
        raise RuntimeError("công cụ lạ")


def t_fal(j, model, inp):
    key = cfg().get("keys", {}).get("fal", "")
    if not key:
        raise RuntimeError("Chưa có khoá fal.ai (Kết nối)")
    H = {"Authorization": "Key " + key, "Content-Type": "application/json"}
    j.step = "Gửi yêu cầu fal.ai"
    r = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://queue.fal.run/{model}", json.dumps(inp).encode(), H), timeout=60).read())
    for _ in range(180):
        st = json.loads(urllib.request.urlopen(urllib.request.Request(r["status_url"], headers=H), timeout=60).read())
        j.step = "fal.ai: " + st.get("status", "")
        if st.get("status") == "COMPLETED":
            break
        time.sleep(5)
    res = json.loads(urllib.request.urlopen(urllib.request.Request(r["response_url"], headers=H), timeout=60).read())
    url = (res.get("video") or {}).get("url") or ((res.get("images") or [{}])[0]).get("url")
    if not url:
        raise RuntimeError("fal.ai không trả file: " + json.dumps(res)[:200])
    out = WS / "out" / f"gen_{int(time.time())}{Path(url.split('?')[0]).suffix or '.mp4'}"
    urllib.request.urlretrieve(url, out)
    j.outputs = [str(out.relative_to(WS))]



def t_burn(j, rel, srt_text, o):
    v = resolve(rel)
    sf = WS / "work" / (v.stem + "_edit.srt")
    sf.write_text(srt_text, encoding="utf-8")
    sz = int(o.get("size", 14)); col = o.get("color", "FFFFFF").lstrip("#")
    bgr = col[4:6] + col[2:4] + col[0:2]
    al = {"duoi": 2, "giua": 5, "tren": 8}.get(o.get("pos", "duoi"), 2)
    style = f"FontName=Arial,FontSize={sz},Bold=1,PrimaryColour=&H00{bgr},OutlineColour=&H00000000,BorderStyle=1,Outline=2,Alignment={al},MarginV=60"
    sp = str(sf).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    out = WS / "out" / f"{v.stem}_sub.mp4"
    j.step = "Chèn phụ đề"
    cmd = [FFMPEG, "-y", "-i", v, "-vf", f"subtitles='{sp}':force_style='{style}'", "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p"]
    cmd += ["-c:a", "copy"] if has_audio(v) else ["-an"]
    run(j, cmd + ["-movflags", "+faststart", out])
    j.outputs = [str(out.relative_to(WS))]


def skill_text(path):
    f = Path(path).resolve()
    ok = [(ROOT / "skills").resolve(), SKILLS_EXT.resolve()]
    if f.name != "SKILL.md" or not any(b in f.parents for b in ok):
        raise ValueError("đường dẫn skill không hợp lệ")
    return f.read_text(errors="replace")[:20000]


# ---------------- http ----------------
class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        p = u.path
        try:
            if p == "/api/doctor":
                return self.send(200, {"version": VERSION, "tools": doctor(), "workspace": str(WS)})
            if p == "/api/config":
                c = cfg()
                return self.send(200, {"provider": c.get("provider", ""), "model": c.get("model", ""),
                                       "keys": {k: bool(v) for k, v in c.get("keys", {}).items()}})
            if p == "/api/info":
                return self.send(200, info(q["file"][0]))
            if p == "/api/frames":
                return self.send(200, frames(q["file"][0], int(q.get("n", ["8"])[0])))
            if p == "/api/voices":
                return self.send(200, {"edge": VOICES["edge"], "say": [("Linh", "Linh (macOS, Việt)"), ("Samantha", "Samantha (macOS, Anh)")], "openai": [("alloy", "alloy"), ("nova", "nova"), ("onyx", "onyx")], "sfx": list(SFX)})
            if p == "/api/skill":
                return self.send(200, {"text": skill_text(q["path"][0])})
            if p == "/api/skills":
                return self.send(200, list_skills())
            if p == "/api/prompts":
                return self.send(200, prompts_data())
            if p == "/api/kv":
                f = kv_path(q["key"][0]); return self.send(200, {"v": json.loads(f.read_text()) if f.exists() else None})
            if p == "/api/jobs":
                return self.send(200, [x.json() for x in list(JOBS.values())[-30:]][::-1])
            if p == "/api/templates":
                d = ROOT / "templates"; return self.send(200, [json.loads(f.read_text()) for f in sorted(d.glob("*.json"))] if d.exists() else [])
            if p == "/api/job":
                j = JOBS.get(q["id"][0])
                return self.send(200, j.json() if j else {"error": "không có job"})
            if p == "/api/files":
                out = []
                for d in ("in", "out"):
                    for f in sorted((WS / d).glob("*"), key=lambda x: -x.stat().st_mtime)[:50]:
                        if f.is_file():
                            out.append({"path": f"{d}/{f.name}", "size": f.stat().st_size})
                return self.send(200, out)
            if p.startswith("/files/"):
                f = resolve(urllib.parse.unquote(p[7:]))
                if not f.is_file():
                    return self.send(404, {"error": "không thấy file"})
                data = f.read_bytes()
                ct = {"mp4": "video/mp4", "srt": "text/plain; charset=utf-8", "png": "image/png", "webm": "video/webm"}.get(f.suffix[1:], "application/octet-stream")
                return self.send(200, data, ct)
            f = APP / (p.lstrip("/") or "index.html")
            if f.is_dir():
                f = f / "index.html"
            if f.is_file() and APP.resolve() in f.resolve().parents:
                ct = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".png": "image/png", ".css": "text/css", ".mp4": "video/mp4"}.get(f.suffix, "application/octet-stream")
                return self.send(200, f.read_bytes(), ct)
            self.send(404, {"error": "not found"})
        except Exception as e:
            self.send(500, {"error": str(e)})

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        p = u.path
        try:
            if p == "/api/upload":
                name = re.sub(r"[^\w.\-]", "_", urllib.parse.parse_qs(u.query)["name"][0])
                n = int(self.headers.get("Content-Length", 0))
                dst = WS / "in" / name
                with open(dst, "wb") as fh:
                    left = n
                    while left > 0:
                        b = self.rfile.read(min(1 << 20, left))
                        if not b:
                            break
                        fh.write(b)
                        left -= len(b)
                return self.send(200, {"path": f"in/{name}"})
            b = self.body()
            if p == "/api/config":
                c = cfg()
                for k in ("provider", "model", "ollama_url"):
                    if k in b:
                        c[k] = b[k]
                kf = b.get("key_for") or b.get("provider")
                if b.get("key") and kf:
                    c.setdefault("keys", {})[kf] = b["key"]
                save_cfg(c)
                return self.send(200, {"ok": True})
            if p == "/api/kv":
                kv_path(b["key"]).write_text(json.dumps(b["value"], ensure_ascii=False)); return self.send(200, {"ok": True})
            if p == "/api/burn":
                return self.send(200, spawn("burn", t_burn, b["file"], b["srt"], b.get("style", {})).json())
            if p == "/api/tts":
                return self.send(200, spawn("tts", t_tts, b["text"], b.get("engine", "edge"), b.get("voice", ""), b.get("rate", "")).json())
            if p == "/api/scenes":
                return self.send(200, spawn("scenes", t_scenes, b["scenes"], b.get("voice", ""), b.get("format", "9:16")).json())
            if p == "/api/assemble":
                return self.send(200, spawn("assemble", t_assemble, b).json())
            if p == "/api/xfade":
                return self.send(200, spawn("xfade", t_xfade, b["files"], b.get("kind", "fade"), float(b.get("dur", 0.5))).json())
            if p == "/api/sfx":
                return self.send(200, spawn("sfx", t_sfx, b["name"]).json())
            if p == "/api/skill_import":
                return self.send(200, spawn("skill", t_skill_import, b["repo"]).json())
            if p == "/api/prompts_sync":
                return self.send(200, spawn("prompts", t_prompts_sync).json())
            if p == "/api/install":
                return self.send(200, spawn("install", t_install, b["tool"]).json())
            if p == "/api/fal":
                return self.send(200, spawn("fal", t_fal, b["model"], b.get("input", {})).json())
            if p == "/api/download":
                return self.send(200, spawn("download", t_download, b["url"]).json())
            if p == "/api/transcribe":
                return self.send(200, spawn("transcribe", t_transcribe, b["file"], b.get("lang", "auto")).json())
            if p == "/api/process":
                return self.send(200, spawn("process", t_process, b["file"], b.get("options", {})).json())
            if p == "/api/render":
                return self.send(200, spawn("render", t_render, b.get("comp", "TitleCard"), b.get("props", {})).json())
            if p == "/api/blender":
                return self.send(200, spawn("blender", t_blender, b.get("script", "")).json())
            if p == "/api/llm":
                return self.send(200, {"text": llm(b["prompt"], b.get("system", ""))})
            self.send(404, {"error": "not found"})
        except Exception as e:
            self.send(500, {"error": str(e)})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 7860))
    print(f"Xưởng Video v{VERSION}: http://127.0.0.1:{port}  (workspace: {WS})")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()

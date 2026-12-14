#!/usr/bin/env python
"""Cắt thêm trên trục DỰNG (sau cut_master): bỏ các khoảng [khung bắt đầu, khung kết thúc) – tiếng "ờ/ừm" sót, nguyên âm ngân kéo dài –
rồi dựng lại master_video.mp4 / voice_cut.wav / master_voice.wav và đổi mốc CAM_PLAN + SEGS trong edit_config.py cho khớp.

Chạy: VIDEO_DIR=Projects/<DựÁn>/<Series>/Videos/<video> .venv/bin/python -I scripts/trim_master.py <removals.json>
removals.json = [[start_frame, end_frame], ...] trên trục dựng HIỆN TẠI (30fps). Bản gốc lưu ở Work/pre_trim/ (chỉ lần đầu).
In ra bản đồ cũ→mới để đổi mốc popup/phụ đề (Work/trim_map.json: danh sách khoảng đã bỏ, cộng dồn qua các lần).
"""
import json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _video import W, VIDEO, cfg

FF = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
FPS = 30
rem = sorted((int(a), int(b)) for a, b in json.load(open(sys.argv[1])))
N = sum(b - a for a, b, _ in cfg.SEGS)
keep, cur = [], 0
for a, b in rem:
    assert a >= cur and b > a and b <= N, (a, b, cur, N)
    if a > cur: keep.append((cur, a))
    cur = b
if cur < N: keep.append((cur, N))
newN = sum(b - a for a, b in keep)


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr[-1500:])
    return r.stderr


bk = W + "pre_trim/"
if not os.path.isdir(bk):
    os.makedirs(bk)
    for f in ("master_video.mp4", "voice_cut.wav", "master_voice.wav", "words_edit.json", "captions.json", "words_final.json"):
        if os.path.exists(W + f): shutil.copy2(W + f, bk + f)
    shutil.copy2(str(VIDEO / "edit_config.py"), bk + "edit_config.py")
src_v, src_a = bk + "master_video.mp4", bk + "voice_cut.wav"
assert not os.path.exists(W + "trim_map.json"), "đã cắt thêm một lần; dùng bản trong pre_trim/ làm gốc: xóa Work/trim_map.json nếu muốn làm lại từ đầu"

# VIDEO
parts = [f"[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v{i}]" for i, (a, b) in enumerate(keep)]
vf = ";".join(parts) + ";" + "".join(f"[v{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=1:a=0,fps={FPS},format=yuv420p[v]"
sh([FF, "-y", "-loglevel", "error", "-i", src_v, "-filter_complex", vf, "-map", "[v]", "-c:v", "libx264", "-crf", "12", "-preset", "medium",
    "-g", str(FPS), "-keyint_min", str(FPS), "-an", "-movflags", "+faststart", W + "master_video.mp4"])

# AUDIO: fade 10ms hai đầu mỗi đoạn giữ (như cut_master)
ap, al = [], []
for i, (a, b) in enumerate(keep):
    s, e = a / FPS, b / FPS; d = e - s
    ap.append(f"[0:a]atrim=start={s:.6f}:end={e:.6f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.010,afade=t=out:st={d-0.010:.6f}:d=0.010[a{i}]")
    al.append(f"[a{i}]")
af = ";".join(ap) + ";" + "".join(al) + f"concat=n={len(keep)}:v=0:a=1[a]"
sh([FF, "-y", "-loglevel", "error", "-i", src_a, "-filter_complex", af, "-map", "[a]", "-ar", "48000", "-c:a", "pcm_s16le", W + "voice_cut.wav"])
out = sh([FF, "-hide_banner", "-i", W + "voice_cut.wav", "-af", "loudnorm=I=-13:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
j = json.loads(out[out.rindex("{"): out.rindex("}") + 1])
ln = (f"loudnorm=I=-13:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
      f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
sh([FF, "-y", "-loglevel", "error", "-i", W + "voice_cut.wav", "-af", ln + ",alimiter=limit=0.56:attack=3:release=50:level=disabled,pan=stereo|c0=c0|c1=c0",
    "-ar", "48000", "-c:a", "pcm_s16le", W + "master_voice.wav"])


def remap(f):
    return f - sum(min(max(f - a, 0), b - a) for a, b in rem)


# edit_config.py: SEGS (tách tại khoảng bỏ) + CAM_PLAN
segs, acc = [], 0
for a, b, why in cfg.SEGS:
    lo, hi = a, b; pos = acc
    for ra, rb in rem:
        if rb <= pos or ra >= pos + (b - a): continue
        cut_a, cut_b = max(ra, pos), min(rb, pos + (b - a))
        if cut_a > pos + (lo - a): segs.append((lo, a + (cut_a - pos), why)); why = why + " (sau bỏ ngân)"
        lo = a + (cut_b - pos)
    if hi > lo: segs.append((lo, hi, why))
    acc += b - a
assert sum(b - a for a, b, _ in segs) == newN, (sum(b - a for a, b, _ in segs), newN)
cam = [[remap(a), remap(b), c] for a, b, c in cfg.CAM_PLAN]
cam = [c for c in cam if c[1] > c[0]]
p = VIDEO / "edit_config.py"; s = p.read_text(encoding="utf8")
s = re.sub(r"SEGS = \[.*?\n\]\n", "SEGS = [\n" + "\n".join(f"    ({a}, {b}, {json.dumps(w, ensure_ascii=False)})," for a, b, w in segs) + "\n]\n", s, count=1, flags=re.S)
s = re.sub(r"CAM_PLAN = \[.*?\]\]\n", "CAM_PLAN = " + json.dumps(cam) + "\n", s, count=1, flags=re.S)
p.write_text(s, encoding="utf8")
json.dump({"removed": rem, "old_frames": N, "new_frames": newN}, open(W + "trim_map.json", "w"))
print(f"đã bỏ {sum(b-a for a,b in rem)} khung ({sum(b-a for a,b in rem)/FPS:.2f}s): {N} -> {newN} khung ({newN/FPS:.2f}s); CAM_PLAN = {cam}")

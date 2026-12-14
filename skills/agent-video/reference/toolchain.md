# Công cụ và công thức lệnh

Đường dẫn: FFmpeg `FF=/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg` (ffprobe cùng thư mục; có libass, xfade, vidstab, libplacebo, zscale). Python `.venv/bin/python -I` (faster-whisper, yt-dlp, Pillow, opencv-python-headless, numpy). Node ở `~/.javis/node/bin` (`export PATH=/Users/matthew/.javis/node/bin:$PATH`). Remotion 4.0.541 – mọi gói `@remotion/*` phải **cùng một phiên bản** (cài bằng `npm i --save-exact @remotion/<gói>@4.0.541`). Python thêm: `edge-tts` (giọng đọc miễn phí). Swift: `swiftc` (Xcode CLT) biên dịch `vision_matte`. Gói đã cài: cli, google-fonts, transitions, light-leaks, motion-blur, shapes, noise (+ paths, captions, media-utils, elevenlabs, openai-whisper đi kèm).

## Kiểm kê
```bash
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,codec_name:stream_side_data=rotation:format=duration -of csv=p=0 clip.mov   # xoay -90 = dọc
ffprobe -v error -select_streams a -show_entries stream=channels -of csv=p=0 clip.mov
# contact sheet: 1 khung/ giây, 10 cột
$FF -i clip.mov -vf "fps=1,scale=-2:300,tile=10x4" -frames:v 1 sheet.jpg
# khung tại thời điểm
$FF -ss 12.5 -i clip.mov -frames:v 1 f.png
```

## Âm thanh
```bash
# tách 16k (Whisper) và 48k (phân tích/ cắt)
$FF -i clip.mov -vn -ac 1 -ar 16000 raw16k.wav ; $FF -i clip.mov -vn -ac 1 -ar 48000 raw48k.wav
# đo loudness + đỉnh
$FF -hide_banner -nostats -i out.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I:|LRA:|Peak:)"
# chuẩn hóa giọng (2 lượt trong cut_master.py); nhanh 1 lượt:
$FF -i in.wav -af "loudnorm=I=-13:TP=-1.5:LRA=11,alimiter=limit=0.56:attack=3:release=50:level=disabled,pan=stereo|c0=c0|c1=c0" out.wav
# lọc ồn
$FF -i in.wav -af "highpass=f=80,afftdn=nr=12:nf=-40" out.wav          # hoặc arnndn=m=model.rnnn
# hạ nhạc khi có giọng (ducking)
$FF -i voice.wav -i music.wav -filter_complex "[1:a][0:a]sidechaincompress=threshold=0.05:ratio=8:attack=20:release=400[m];[0:a][m]amix=inputs=2:normalize=0[a]" -map "[a]" mix.wav
# bỏ khoảng lặng dài (thô; ưu tiên cắt tay theo script)
$FF -i in.wav -af "silenceremove=stop_periods=-1:stop_duration=0.5:stop_threshold=-45dB" out.wav
```
Tìm khoảng lặng (Python): đường bao 10 ms (`numpy`, RMS dB), ngưỡng −50 dB, ≥ 0.12 s → danh sách (bắt đầu, kết thúc); điểm cắt = lề giữa lặng, cách tiếng 0.06 s đầu/ 0.10 s đuôi. Clip bị cổng nhiễu có sàn −75…−180 dBFS (số 0 số) → cắt sạch.

## Cắt, ghép, khung hình
```bash
# cắt chính xác khung theo lưới 30 fps, nhiều đoạn (xem scripts/cut_master.py): trim=start_frame:end_frame + concat
# nối nhiều clip khác fps/ kích thước → một nguồn 1440x2560 30fps:
$FF -i in.mov -vf "scale=1440:2560:flags=lanczos,fps=30,format=yuv420p" -af "aresample=48000,apad" -c:v libx264 -crf 12 -preset fast -g 30 -c:a pcm_s16le part.mov
$FF -f concat -safe 0 -i parts.txt -c copy joined.mov
# crop 9:16 quanh mặt từ 4K dọc: crop=1600:2844:380:400,scale=1440:2560
# proxy B-roll 4K HEVC → 1080x1920 h264 không tiếng
$FF -i b.mov -vf "scale=1080:1920:flags=lanczos,fps=30,format=yuv420p" -an -c:v libx264 -crf 20 -preset fast -g 30 -movflags +faststart proxy.mp4
```
Lưu ý zsh: `rm -f glob*` báo lỗi nếu không khớp (`no matches found`); dùng `setopt nonomatch` hoặc `find … -delete`. BSD `sed -i ''` (macOS) khác GNU; chỗ nào có dấu `;` + khoảng trắng dễ lỗi → dùng Python/Edit.

## Tốc độ, ổn định, nội suy (chỉ cho B-roll/ cảnh không lời)
```bash
$FF -i b.mp4 -filter:v "setpts=0.5*PTS" -an fast2x.mp4                       # nhanh 2×
$FF -i b.mp4 -filter:v "setpts=2.0*PTS,minterpolate=fps=30:mi_mode=mci" -an slow.mp4   # chậm 0.5× có nội suy
# speed ramp: tách đoạn, mỗi đoạn setpts khác nhau rồi concat
# ổn định rung nhẹ (2 lượt)
$FF -i s.mp4 -vf vidstabdetect=shakiness=6:result=t.trf -f null - && $FF -i s.mp4 -vf vidstabtransform=input=t.trf:zoom=3:smoothing=15 out.mp4
```
Giọng không đổi tốc độ (yêu cầu người dùng). `atempo` chỉ dùng cho SFX.

## Màu
```bash
# HLG/HDR iPhone → SDR bt709 (đã thử chạy; nguồn thật đã gắn thẻ HLG thì bỏ `setparams`, file không gắn thẻ thì giữ để zscale biết đầu vào)
$FF -i hdr.mov -vf "setparams=colorspace=bt2020nc:color_primaries=bt2020:color_trc=arib-std-b67,zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p" sdr.mp4
$FF -i in.mp4 -vf "eq=brightness=0.03:contrast=1.05:saturation=1.05" out.mp4
$FF -i in.mp4 -vf "curves=r='0/0 0.5/0.52 1/1':g='0/0 0.5/0.5 1/1':b='0/0 0.5/0.47 1/1'" out.mp4
$FF -i in.mp4 -vf "lut3d=file.cube" out.mp4                                   # LUT
```

## Chuyển cảnh/ hòa trộn ngoài Remotion
`xfade` + `acrossfade` – xem `transitions-cinematic.md`. Chồng ảnh/ logo: `overlay=x:y:enable='between(t,0,2.7)'`. Phụ đề cứng: `subtitles=file.ass` (libass) hoặc để Remotion vẽ.

## Phiên âm
```bash
VIDEO_DIR=… ; .venv/bin/python -I scripts/transcribe_probs.py Work/raw16k.wav Work/words_large.json large-v3   # có xác suất từ, VAD bật
.venv/bin/python -I scripts/transcribe_probs.py Work/raw16k.wav Work/words_small.json small
```
Chạy nền (`run_in_background`), **một job một lần** (kiểm `ps` trước khi chạy lại). Clip 4K nhiều đoạn: tách tiếng ra WAV từng clip, phiên âm song song 2 job là tối đa (CPU).

## Remotion
```bash
npm run typecheck
# Studio: preview_start name "remotion-studio" (cổng 3123) → /<CompositionId>
npx remotion still src/index.ts <Id> out.png --frame=N "--browser-executable=/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --chrome-mode=chrome-for-testing
npx remotion render src/index.ts <Id> Work/render_raw.mp4 "--browser-executable=…" --chrome-mode=chrome-for-testing --codec=h264 --crf=16 --pixel-format=yuv420p --audio-codec=aac --audio-bitrate=256k --concurrency=3
# render nhỏ để duyệt nhanh: thêm --scale=0.3 rồi ffmpeg select khung
$FF -i render_raw.mp4 -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart -c:a copy Output/<tên>.mp4
```
Chrome headless mặc định của Remotion treo trên máy này → luôn dùng Google Chrome có sẵn. `<OffthreadVideo>` + `trimBefore` (không dùng `startFrom` cũ). Nguồn 4K HEVC nặng cho Studio → dùng master 1440p/ proxy.

## Python phân tích nhanh
- **Đo rung**: OpenCV `cv2.phaseCorrelate` giữa khung k và k+2 trên vùng tường tĩnh (grayscale, 270 px rộng, 150 hàng trên) → (dx,dy) → rms theo cửa sổ 10 s; so với median toàn clip.
- **Mức âm tại điểm cắt**, **khoảng lặng**, **đo da/áo giữa hai cam**: `numpy` + `cv2` (YCrCb mặt nạ da).
- **Probe Whisper**: cắt mảng âm thanh [a,b] + 0.3 s lặng hai đầu → `WhisperModel('large-v3').transcribe(vad_filter=False)`; so sánh nhiều `b` quanh nghi vấn.
- Cảnh báo: `.venv` chạy với `-I` (bỏ qua thư mục hiện tại); numpy/PIL chỉ có trong `.venv`, không có ở `python3` hệ thống.

## Phương án mở rộng (chưa có sẵn – nói thẳng khi cần)
- Tách nền: **đã có** (`remove_bg.py`, Apple Vision). Chỉ khi Vision không đủ mới cân nhắc RobustVideoMatting/ `rembg` (cần PyTorch/ onnxruntime + tải model; báo người dùng trước).
- Ghép nhép môi (lip-sync) cho giọng AI: chưa có.
- Clone giọng, dịch/ lồng tiếng đa ngôn ngữ: `@remotion/elevenlabs` (cần khóa), hoặc dịch vụ ngoài.
- Tạo ảnh AI: miễn phí `scripts/genai_free.py` (xem `genai-free.md`); trả phí `scripts/gen_image.py` (OpenAI), Higgsfield trong phiên (cần gói). Video AI: chưa có nguồn miễn phí ổn định.
- Nhạc có bản quyền: không tải/ nhúng nhạc không rõ nguồn; dùng `make_music.py` tổng hợp hoặc nhạc người dùng cung cấp (`<series>/Ref/music.mp3`).

---
name: skill-affiliate-video
description: Quy trình Việt hóa video affiliate từ Douyin – tải video, OCR + phiên âm, dịch Trung→Việt, che chữ Trung (khung kính mờ hoặc hộp vàng chữ đen), lồng voice nữ tiếng Việt, xuất 2 bản (chỉ sub / sub + voice). Dùng khi người dùng đưa link Douyin và nhờ "việt hóa", "dịch sub", "làm bản voice".
---

# Skill: dựng video affiliate từ video Douyin

Đúc kết từ 6 video đã làm (Douyin-Dich mẫu 01–02, CLIO, 3CE; Dolly, MODOFO, Qcooko do phiên khác). Trả lời người dùng bằng tiếng Việt.

## 0. Đầu ra chuẩn (mỗi video mẫu = 2 bản)
1. **Bản sub**: chữ Việt che chữ Trung, **giữ nguyên âm thanh gốc**.
2. **Bản sub + voice nữ**: cùng hình, giọng nữ Việt đọc từ chính sub; **tiếng Trung bị tắt** (Demucs), nhạc/SFX giữ. Ghi chú "giọng đọc AI" khi đăng.
Cấu trúc: `Projects/Affiliate-Douyin/<Series>/Videos/<slug>/{Raw,Work,Output,Broll,Ref}` + `brief.md`. Tạo bằng `.venv/bin/python -I scripts/new_video.py Affiliate-Douyin <Series> <slug> --title "…"`. Clip gốc là `Raw/sample.mp4`.

## 1. Kiểu chữ (người dùng chọn theo từng series)
| Kiểu | Dùng cho | Cách |
|---|---|---|
| **Khung kính mờ** (frosted) | Douyin-Dich 01–02 | blur + tint tối bo góc, chữ trắng Helvetica Neue Bold; `kind` = sub / sticker / label / tag |
| **Chữ đen trên hộp vàng** | CLIO, 3CE | hộp `#FFD614` bo góc, chữ đen, đặt đúng bbox chữ Trung (che hẳn), bóng đổ nhẹ; `kind="yellow"` |
Cả hai nằm trong `scripts/douyin_localize.py`. Chữ Việt tối đa 2 dòng, tự co cỡ. Font Helvetica Neue **không có 「」** → dùng “ ”. Thẻ/mã màu: làm theo yêu cầu (bỏ hết, hay dịch). Chữ Latin (`#c*lio02`, `Mono Pink`) giữ nguyên, không che.

## 2. Tải video Douyin (phải nhớ – yt-dlp bị 403)
1. `https://v.douyin.com/<mã>/` → `curl -sIL -A <UA iPhone>` lấy `video id` ở `Location`.
2. Mở `https://www.iesdouyin.com/share/video/<id>/` trong **Browser pane đặt chế độ mobile** (`resize_window` preset `mobile`; desktop sẽ bị đẩy sang feed/đăng nhập). Đọc `window._ROUTER_DATA.loaderData['video_(id)/page'].videoInfoRes.item_list[0]` → `video.play_addr.url_list[0]`, `desc`, kích thước.
3. Tải bằng curl, bỏ watermark: đổi `playwm` → `play`, `ratio=1080p`, `-e https://www.iesdouyin.com/ -A <UA iPhone>`. Video 3–6 phút tải vài phút → chạy nền.
4. Ghi `Raw/nguon.txt` (link + id). Xong thì đóng tab Browser (video đang phát).
**Không** gọi API nội bộ Douyin bằng fetch/cookie (bị chặn, và không nên). Chỉ tải video người dùng đưa. Đừng bảo người dùng tự tải trước khi thử hết cách trên.

## 3. Lấy chữ + lời
- Âm: `ffmpeg … -ac 1 -ar 16000 Work/orig16k.wav` → `scripts/transcribe_zh_novad.py` (Whisper large-v3, **`vad_filter=False`**, `no_speech_threshold=0.9`; có VAD là bịa câu; video chỉ có nhạc cũng bịa → kiểm bằng phổ/OCR).
- Chữ trên hình: `ffmpeg fps=5,scale=540` → `scripts/bin/ocr_zh <thư mục khung>` (Apple Vision zh-Hans) → `Work/ocr5.json`. Sticker phóng từ nhỏ nên OCR đọc trễ ~0.2 s.
- Gom thành cue: `VIDEO_DIR=… scripts/douyin_cues.py` → `Work/cues.json` (id, t0, t1, x, y, w, h, zh). Gộp biến thể OCR sai chữ, gộp chữ "đang gõ dở". **Khóa cues.json** (copy `cues_draft.json`) rồi mới dịch theo id.
- OCR sai chữ cách điệu → đối chiếu Whisper. Dải y>0.945 (chú thích đáy) và y<0.045 (thẻ góc) tách riêng thành `STATIC`.

## 4. Dịch + hỏi người dùng
- Hỏi **trước khi đốt chữ** (AskUserQuestion, tối đa 3–4 câu): tên màu/sản phẩm, tiếng lóng, từ chuyên ngành. Ghi quyết định vào `brief.md`.
- Dịch ngắn gọn (tiếng Việt dài hơn tiếng Trung → voice phải tăng tốc). Mẹo: câu kết bằng `,` = còn tiếp; `. ! ?` = hết câu (dùng gom voice).
- Viết `Videos/<slug>/trans.py`:
  - `TRANS = {id: "vi"}`; `"*vi"` = sticker/nhãn (không đọc voice); `""` = chỉ che mờ; `"-"` = nhiễu OCR (vẫn che mờ, trừ id trong `CFG["DROP"]`); `("vi", {t0,t1,x,y,w,h,px,pady,vpad})` ghi đè.
  - `EXTRA = [dict(t0,t1,box=(x0,y0,x1,y1),vi,voice=True|False)]` cho chữ OCR bỏ sót (sticker cách điệu, chữ cuộn); `STATIC` = thẻ cố định; `CFG` = tên file ra, `BLUR_SIGMA`, `PIN/POUT`, `MAXRATE`, `BG_AUDIO`, `VOICE_NAME/RATE`…
- `VIDEO_DIR=… .venv/bin/python -I scripts/douyin_gen_spec.py` sinh `localize_spec.py` (ITEMS + VOICE). **Không sửa tay spec**, sửa `trans.py` rồi sinh lại.

## 5. Dựng hình (Python, không phải Remotion)
- `scripts/douyin_localize.py still <t…>` xuất khung tĩnh để kiểm; `sub` render cả video (ffmpeg pipe → cv2 blur ở 1/4 độ phân giải, ROI riêng từng khung → ~7–10 khung/giây).
- Hộp vàng nối tiếp cùng dải: hộp sau rộng ≥ hộp trước, hộp trước giữ tới `t0_sau + 0.05 s` để không lòi mép chữ Trung cũ. `PIN 0.13 / POUT 0.09` (OCR 5 khung/s nên chữ mới hiện sớm hơn mốc).
- **Không `pkill` tiến trình render**: ffmpeg mồ côi vẫn ghi vào cùng file ra → mp4 hỏng ("Invalid NAL unit"). Muốn dừng thì để chạy xong hoặc xóa cả file rồi chạy lại; chạy nền, đợi bằng vòng `until`.
- Render 1080×1920 30 fps `libx264 crf16`, `bt709/tv`. Video 5:44 ≈ 17 phút, 3:30 ≈ 10 phút. File ~150–290 MB.

## 6. Voice nữ
1. Demucs bỏ giọng Trung: `ffmpeg … -ac 2 -ar 44100 Work/orig_audio.wav` → `.venv/bin/demucs -n htdemucs --two-stems vocals -o Work/demucs Work/orig_audio.wav` → `BG_AUDIO="Work/demucs/htdemucs/orig_audio/no_vocals.wav"`. (Không dùng `--mute-orig`; xem memory "Tắt tiếng Trung giữ SFX".)
2. `scripts/douyin_voice.py synth` — edge-tts `vi-VN-HoaiMyNeural` +8%, cache `Work/voice_lines/`. Dịch vụ hay từ chối ngẫu nhiên → script thử biến thể dấu câu/tốc độ, rồi **tách đôi câu** đọc từng nửa. Không cần khóa API.
3. `douyin_voice.py mix` — đặt câu đúng `t0`, tăng tốc ≤ `MAXRATE` (1.45) rồi mới lấn khoảng trống sau, sidechain hạ nhạc nền dưới voice, `loudnorm −15 LUFS` → `Work/audio_mix.wav`. Xem `Work/mix.log`: "trôi tối đa" và các câu trễ >0.6 s.
4. Ghép bản voice **không render lại hình**: `ffmpeg -i <bản sub>.mp4 -i Work/audio_mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -ar 44100 -shortest -movflags +faststart <bản voice>.mp4`.
(Khóa Vbee chưa có trong môi trường; nếu người dùng muốn giọng Vbee thì xem `tts-vbee.md`.)

## 7. QA bắt buộc trước khi giao
1. `ffmpeg -v error -i out.mp4 -f null -` → 0 dòng lỗi (cả 2 bản).
2. Xuất 3 khung/giây (`scale=720`) → `ocr_zh` → tìm cụm CJK ≥2 ký tự, conf ≥0.3. Hit lẻ 1 khung ở chỗ chuyển câu / chữ Latin xoay trên vỏ son = nhiễu; hit lặp nhiều khung = bỏ sót thật → thêm `EXTRA`/ghi đè rồi render lại.
3. **Duyệt tay**: ghép contact sheet mỗi 6 s (tile 216 px) – OCR không đọc được chữ cách điệu/cong (đã gặp "黄粉的渐变色", "眞的好美", "内双小菜", chữ cuộn "向四周晕染开").
4. `ebur128`: sub ≈ −14…−16 LUFS; voice ≈ −15 LUFS (đỉnh ≤ −1 dBFS).
5. Không nghe được bằng tai → nói rõ với người dùng; nêu các câu dịch còn nghi và đoạn voice trễ.

## 8. Báo cáo cho người dùng
Link 2 file mỗi video (đường dẫn tương đối), số cụm chữ Trung còn lại sau QA, câu dịch nghi ngờ, đoạn voice lệch nhịp, cách sửa (báo timestamp → sửa `trans.py` → render lại ~10 phút). Mở video bằng `SendUserFile` (`display: render`) khi người dùng muốn xem.

## 9. Bẫy đã gặp
- Trang Douyin desktop tự nhảy sang feed sau vài giây; blob video không tải được → dùng iesdouyin + mobile.
- Whisper VAD bịa lời; OCR sai chữ cách điệu → luôn đối chiếu hai nguồn.
- Anti-overlap sai làm mất hộp (cue sau cùng vị trí xóa cue trước) → nay dùng "giữ hộp trước tới t0 sau".
- `CFG` trong `trans.py` ghi đè mặc định của gen_spec (đặt PIN/POUT ở đó).
- `sed -i` trên macOS cần `-i ''`; zsh không tách `set -- $pair` → dùng bash script cho vòng lặp.
- Bản đầu render chậm vì blur toàn khung sigma lớn → blur theo ROI + 1/4 độ phân giải.

## 10. Lệnh nhanh
```bash
export VIDEO_DIR=Projects/Affiliate-Douyin/<Series>/Videos/<slug>
.venv/bin/python -I scripts/douyin_cues.py          # OCR → cues_draft.json (rồi copy thành cues.json)
.venv/bin/python -I scripts/douyin_gen_spec.py      # trans.py → localize_spec.py
.venv/bin/python -I scripts/douyin_localize.py still 12.5 40
.venv/bin/python -I scripts/douyin_localize.py sub  # chạy nền
.venv/bin/python -I scripts/douyin_voice.py synth && .venv/bin/python -I scripts/douyin_voice.py mix
```
Ví dụ hoàn chỉnh: `Projects/Affiliate-Douyin/3CE/Videos/2026-11_3ce-mau-01/` và `CLIO/Videos/2026-11_clio-mau-01/` (có `trans.py`, `brief.md`).

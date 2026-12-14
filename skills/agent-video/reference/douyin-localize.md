# Việt hóa video Douyin (affiliate): sub Việt có khung che chữ Trung + voice nữ

Thư mục: `Projects/Affiliate-Douyin/Douyin-Dich/Videos/<slug>/` (Raw/ Work/ Output/ localize_spec.py brief.md). Mỗi video mẫu ra **2 bản**: chỉ sub (giữ nguyên Sound) và sub + voice nữ.

## Quy trình đã chạy (19/11/2026)
1. **Tải mẫu**: yt-dlp báo "Fresh cookies" (Douyin 403). Cách chạy được: mở link trong Browser pane → `javascript_tool` lấy `video > source` (URL zjcdn) → `curl -e https://www.douyin.com/ -A <UA>` (chỉ video người dùng đưa). Chất lượng web: 540×960 / 720×1280.
2. **Lời nói**: Whisper large-v3 `language=zh`, **`vad_filter=False`**, `no_speech_threshold=0.9` (có VAD thì trả toàn câu bịa "请不吝点赞…/中文字幕提供"). Video chỉ có nhạc → Whisper cũng bịa: kiểm bằng phổ + OCR.
3. **Chữ trên hình**: OCR Apple Vision (`swiftc` file nhỏ VNRecognizeTextRequest, zh-Hans) trên khung 3–10 fps → phụ đề cứng (dải y≈72–78 %), thẻ góc, sticker. Sticker phóng từ nhỏ nên OCR đọc trễ ~0.2 s → nới `PAD_IN`. OCR vùng cắt (crop theo từng sticker, 10 fps) cho mốc xuất hiện + bounding box.
4. **Dịch**: hỏi người dùng các chỗ tối nghĩa (tên màu, chữ lóng) trước khi đốt chữ.
5. **Dựng**: `scripts/douyin_localize.py` (Python, không Remotion): phóng 1080×1920, làm mờ cv2 vùng chữ Trung (khung kính bo góc, nhuộm nhẹ) + chữ Helvetica Neue Bold; `sub|voice|still`. QA: render → OCR bản xuất tìm CJK còn sót (bỏ nhiễu "INTO YOU" xoay trên vỏ son bị OCR thành 工/今/个).
6. **Voice**: `scripts/douyin_voice.py synth|mix` (edge-tts `vi-VN-HoaiMyNeural`, tự thử biến thể khi dịch vụ từ chối ngẫu nhiên; ép câu vào khung tối đa 1.3×; sidechain hạ âm gốc; loudnorm −15 LUFS).
Đạt: video 02 có 83 câu, lệch ≤0.2 s. Chưa nghe lại bằng tai (không nghe được).

## Quy ước
- Thẻ/mã màu: theo yêu cầu người dùng (video 02: bỏ hết).
- Giọng AI: ghi chú "giọng đọc AI" khi đăng.


## Kiểu chữ đen / hộp vàng (CLIO, 3CE – 20/11/2026) – video dài, nhiều dòng
Pipeline mới, ra từ OCR thay cho spec viết tay:
1. Tải: mở `https://www.iesdouyin.com/share/video/<id>/` trong Browser pane **ở chế độ mobile** (`resize_window` preset mobile; desktop bị đẩy sang feed/đăng nhập) → đọc `window._ROUTER_DATA.loaderData['video_(id)/page'].videoInfoRes.item_list[0].video.play_addr.url_list[0]` → `curl -e https://www.iesdouyin.com/ -A <UA iPhone>` với đường dẫn `/aweme/v1/play/?video_id=…&ratio=1080p` (bỏ `playwm`).
2. `ffmpeg fps=5,scale=540` → `scripts/bin/ocr_zh` → `Work/ocr5.json`; `scripts/douyin_cues.py` gom thành cue (id khóa) `Work/cues.json`; Whisper `scripts/transcribe_zh_novad.py` để đối chiếu câu OCR sai.
3. Viết `trans.py` (TRANS theo id; `*` = sticker không đọc voice; `-` = che mờ nhiễu OCR; `DROP` = bỏ; tuple `(vi, {t0,t1,x,y,w,h,px})` ghi đè; `EXTRA`/`STATIC` thêm tay) → `scripts/douyin_gen_spec.py` sinh `localize_spec.py` (kind `yellow`, `tag`) và VOICE (gộp cue liền thành câu).
4. `douyin_localize.py sub` (nhanh: blur ở 1/4 độ phân giải, ROI riêng từng khung) → QA: xuất 3 khung/s, OCR tìm cụm CJK ≥2 ký tự còn sót, sửa `trans.py`, render lại.
5. Voice: `douyin_voice.py synth` (tự tách đôi câu khi edge-tts từ chối) + `mix` (MAXRATE 1.45, BG_AUDIO Demucs `no_vocals`), rồi ghép `ffmpeg -c:v copy` với `audio_mix.wav`.
Lưu ý: **không `pkill` tiến trình render** – ffmpeg mồ côi còn ghi vào cùng file ra, làm hỏng mp4. Chữ Việt tối đa 2 dòng; font Helvetica Neue không có 「」 (dùng “ ”).

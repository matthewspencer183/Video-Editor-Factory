# Giọng đọc / lồng tiếng: Text-to-speech Vbee

Công cụ: `scripts/vbee_tts.py` (Python stdlib + ffmpeg). Tài liệu hãng: https://api-docs.vbee.vn (đã đọc 10/11/2026). **Script viết theo tài liệu công khai, CHƯA chạy thật với khóa** – lần đầu dùng chạy thử một câu ngắn và báo kết quả cho người dùng.

## Khóa (người dùng tự đặt, không dán vào chat)
1. Vào https://studio.vbee.vn/apps → **Tích hợp API** → **Tạo ứng dụng** → chọn hạn dùng (7/30/60/90 ngày, vĩnh viễn…) → lấy **App ID** và **token (JWT)**.
2. Trong Terminal của người dùng (không phải chat):
```bash
export VBEE_APP_ID="…"
export VBEE_TOKEN="…"
```
3. Script chỉ đọc biến môi trường; không in, không ghi file. Terminal người dùng cần PATH Node (`~/.javis/node/bin`) cho Remotion, còn script này chỉ cần `.venv/bin/python`.
Nếu không có khóa: nói người dùng đặt khóa, **đừng** nhập hộ hay hỏi khóa trong chat; chạy `--dry-run` để xem kế hoạch cắt đoạn.

## Lệnh
```bash
# liệt kê giọng tiếng Việt (mã, tên, giới tính, hệ số tính credit)
.venv/bin/python -I scripts/vbee_tts.py voices --lang vi-VN --gender female

# đọc lời bình → WAV 48 kHz mono (+ .chunks.json mốc từng câu)
.venv/bin/python -I scripts/vbee_tts.py speak --voice hn_female_ngochuyen_full_48k-fhg \
  --file Projects/<DựÁn>/<Series>/Videos/<slug>/loi_binh.txt \
  --out  Projects/<DựÁn>/<Series>/Videos/<slug>/Work/voice_vbee.wav --speed 1.0 --gap 0.35 --norm

# xem kế hoạch cắt đoạn, không gọi mạng
… speak … --dry-run
# văn bản dài (≤100.000 ký tự) / giọng không hỗ trợ realtime
… speak … --async
```
- `--norm`: chuẩn hóa ≈ −15.4 LUFS, đỉnh −5 dBFS, dual-mono stereo (đúng chuẩn giọng Brand A trong Remotion).
- `--gap`: khoảng nghỉ giữa các câu khi ghép (giây); nhịp tự nhiên 0.25–0.45.
- `--speed`: 0.25–1.9 (nên 0.95–1.1 cho lời bình y khoa; **không nhồi tốc độ** để khớp thời lượng – sửa lời cho ngắn lại).

## API (tóm tắt đã xác minh với tài liệu)
- **Realtime/ sync**: `POST https://api.vbee.vn/v1/tts`, header `Authorization: Bearer <token>`, `App-Id: <app id>`, body `{text (≤300 ký tự), mode:"sync", voiceCode, outputFormat: mp3|wav|pcm, bitrate: 8..128, speed: 0.25–1.9, sampleRate}` → trả **nhị phân âm thanh** theo chunk. Realtime chỉ cho một số giọng: HN Ngọc Huyền, SG Tường Vy, HN Mai Phương, SG Lan Trinh, SG Thảo Trinh.
- **Batch/ async**: cùng URL, `mode:"async"`, `text` ≤ 100.000 ký tự, **`webhookUrl` bắt buộc**, tùy chọn `emphasisIntensity` (0–100, bội 10, giọng có nhấn nhá), `clientPause {majorBreak, mediumBreak, paragraphBreak, sentenceBreak}` (giây). Trả `{requestId, status:"PROCESSING"}`; hỏi kết quả `GET https://api.vbee.vn/v1/tts/requests/{requestId}` → `status: COMPLETED` + `audioLink`. Script dùng cách hỏi (polling), webhook là URL giả (`VBEE_WEBHOOK_URL` nếu bạn có thật).
- **Danh sách giọng**: `GET https://vbee.vn/api/public/v1/voices?voiceOwnership=VBEE&languageCode=vi-VN` (header `Authorization` + `App-Id`); trường `code, name, gender, language_code, demo, credit_factor`. Tài liệu ghi tên tham số hai kiểu (snake_case và camelCase) – script dùng camelCase như ví dụ cURL.
- **Bộ cũ (legacy)** `POST https://vbee.vn/api/v1/tts` (`app_id`, `response_type:"indirect"`, `callback_url`, `input_text`, `voice_code`, `audio_type`, `speed_rate`): chỉ dùng nếu bộ mới lỗi; link audio hết hạn sau 3 phút, lưu 3 ngày.
- Lỗi thường: 400 hết credit / sai tham số; 429 `TTS_CCR_MAX_LIMIT_REACHED` (quá số request đồng thời → chạy lại, giảm song song); 500 `TTS_SPEND_CREDITS_FAILED`. Tính phí theo ký tự × `credit_factor` của giọng.

## Mã giọng đã thấy trong tài liệu (lấy danh sách thật bằng lệnh `voices`)
`hn_female_ngochuyen_full_48k-fhg` (HN Ngọc Huyền), `hn_female_maiphuong_vdts_48k-fhg` (HN Mai Phương), `sg_female_lantrinh_vdts_48k-fhg` (SG Lan Trinh), `sg_female_thaotrinh_full_48k-fhg` (SG Thảo Trinh), `sg_female_tuongvy_call_44k-fhg` (SG Tường Vy), `hue_female_huonggiang_full_48k-fhg`, `hn_male_manhdung_news_48k-fhg` (tin tức), `hn_male_thanhlong_talk_48k-fhg` (trò chuyện), `sg_male_minhhoang_full_48k-fhg`, `sg_male_trungkien_vdts_48k-fhg`, `hn_female_hermer_stor_48k-fhg` (kể chuyện), `hn_female_hachi_book_22k-vc`. Chọn giọng hợp thương hiệu bằng cách nghe `demo` link; hỏi người dùng chọn.

## Quy trình lồng tiếng một video
1. **Viết lời bình** (`loi_binh.txt`, mỗi ý một câu, ≤ ~25 từ/câu; số/ viết tắt đọc ra chữ: "1–2 tháng" → "một đến hai tháng", "BS" → "bác sĩ", tên thuốc/ tiếng Anh chú phiên âm nếu đọc sai). Dùng skill `brand-content`/`giong-nguoi-that` cho giọng văn; nội dung y khoa do bác sĩ duyệt.
2. **Thử 1 câu** (`--text`) để người dùng nghe chọn giọng + tốc độ.
3. **Tạo toàn bộ** → `Work/voice_vbee.wav` + `.chunks.json`.
4. **Dựng hình theo giọng** (video không có lời thật): thời lượng mỗi câu = `end − start` trong `.chunks.json`; đặt cảnh/ B-roll/ chuyển cảnh theo mốc câu.
5. **Phụ đề**: mỗi câu là một khối thời gian; chia cụm 2–4 từ trong câu theo tỉ lệ ký tự (hoặc phiên âm lại `voice_vbee.wav` bằng `transcribe_probs.py` để lấy mốc từ chính xác, rồi `make_captions.py` với `EDIT_WORDS`).
6. **Trộn**: thay `master_voice.wav` bằng `voice_vbee.wav` trong `Main.tsx` (`<Audio src>`), giữ nhạc nền −15 dB dưới giọng; đo `ebur128` bản xuất (≈ −12.3 LUFS).
7. **Dịch giọng (đa ngôn ngữ)**: Vbee chủ yếu tiếng Việt. Muốn lồng tiếng sang ngôn ngữ khác hoặc **clone giọng bác sĩ**: không có trong script này; phương án phụ `@remotion/elevenlabs` (đã cài; cần khóa ElevenLabs của người dùng) hoặc dịch lời bình trước rồi dùng giọng của dịch vụ khác. Nói rõ giới hạn, đừng hứa.

## Không có khóa Vbee? Giọng đọc miễn phí
`scripts/tts_free.py` (Edge neural: `vi-VN-HoaiMyNeural` nữ, `vi-VN-NamMinhNeural` nam) – cùng cách dùng, thêm `--words` để có **mốc từ chính xác** cho phụ đề. Đã chạy thật; chất lượng thấp hơn Vbee, dịch vụ không chính thức. Xem `genai-free.md`.

## Lưu ý đạo đức/ pháp lý
- Giọng AI thay giọng bác sĩ thật trong nội dung y khoa: ghi chú "giọng đọc AI" nếu nền tảng yêu cầu; bác sĩ duyệt lời.
- Không clone giọng người thật khi chưa có đồng ý rõ ràng của họ.
- Token là bí mật: không commit, không đưa vào log, không hiển thị trong ảnh chụp màn hình.

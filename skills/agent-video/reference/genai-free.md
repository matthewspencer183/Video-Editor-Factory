# GenAI miễn phí kết hợp vào dựng video

Nguyên tắc: **miễn phí thì chấp nhận chất lượng vừa phải và có hạn mức** – chọn đúng việc cho đúng công cụ, luôn có phương án dự phòng (icon/ stock) và **gắn nhãn AI** khi cần. Nội dung y khoa/ giải phẫu do AI vẽ **không chính xác** → chỉ dùng làm hình trang trí/ gợi ý, bác sĩ duyệt; ưu tiên icon (Iconify) hoặc ảnh thật cho khái niệm cụ thể.

## Bản đồ công cụ (đã thử ở phiên 10/11/2026)
| Việc | Công cụ | Khóa | Thử | Ghi chú thực tế |
|---|---|---|---|---|
| Ảnh minh họa (popup, nền) | `scripts/genai_free.py image --provider horde` (AI Horde, model mặc định `Deliberate`) | không (ẩn danh `0000000000`) hoặc `HORDE_API_KEY` | **chạy thật** | 13 s/ ảnh 512², ra tranh minh họa phong cách ổn nhưng sai nội dung chi tiết (vẽ "đầu người" thay vì nang tóc). Model SDXL xếp hàng rất dài. Ảnh trả về WebP → script đổi đúng định dạng. |
| Ảnh (dự phòng) | `--provider pollinations` | không | **chạy thật** | Giới hạn ≈ 1 ảnh/ 45 s/ IP, hay "at its limit" (script tự chờ). Gói free **đóng dấu "pollinations.ai"** (script yêu cầu cao hơn 64 px rồi cắt dải dưới) và bám prompt kém. Thử vài `--seed`. |
| Ảnh chất lượng cao | `--provider huggingface` (FLUX.1-schnell) | `HF_TOKEN` miễn phí | viết theo tài liệu, **chưa thử** | Hạn mức miễn phí theo tháng. |
| Giọng đọc tiếng Việt | `scripts/tts_free.py` (Edge neural: HoaiMy, NamMinh) | không | **chạy thật** | Có **mốc từ chính xác** (`--words`), cắt lặng đầu/đuôi, tự chia đôi câu khi dịch vụ từ chối (đã gặp). Dịch vụ không chính thức. Vbee (`tts-vbee.md`) tự nhiên hơn nếu có khóa. |
| Phiên âm | Whisper local (`transcribe_probs.py`) | không | chạy thật | Miễn phí, chạy trên máy. |
| Tách nền | Apple Vision (`remove_bg.py`) | không | **chạy thật** | Xem `background-removal.md`. |
| Icon | Iconify (`asset_search.py`) | không | **chạy thật** | Thay thế tốt nhất cho "ảnh AI vẽ icon". |
| Nhạc/ SFX | `make_music.py`, `make_sfx.py` (tổng hợp) | không | chạy thật | Không tải nhạc không rõ nguồn. |
| Video AI | — | — | chưa có nguồn miễn phí ổn định | Nói thẳng; dùng stock (Pexels/ Pixabay) hoặc B-roll thật. |
| LLM viết lời bình/ script | chính Claude trong phiên | — | — | Dùng skill `brand-content`, `giong-nguoi-that`. |

Khóa nào cần: người dùng tự `export` trong Terminal (HF_TOKEN, HORDE_API_KEY, POLLINATIONS_KEY…), **không dán vào chat**.

## Lệnh
```bash
# ảnh popup minh họa phẳng nền trắng (tiếng Anh cho prompt)
.venv/bin/python -I scripts/genai_free.py image "scalp with thinning hair, medical diagram" --style popup --provider horde --out Projects/…/Broll/scalp.png --w 512 --h 512
# phong cách: popup (vector phẳng nền trắng, không chữ) | icon | photo | raw
.venv/bin/python -I scripts/genai_free.py image "cozy clinic room, soft light" --style photo --provider pollinations --out …/bg.jpg --w 1080 --h 1920 --seed 11
# model Horde khác (xem https://aihorde.net/api/v2/status/models?type=image): --model "ICBINP - I Can't Believe It's Not Photography"
# giọng đọc miễn phí + mốc từ
.venv/bin/python -I scripts/tts_free.py speak --file loi_binh.txt --out Projects/…/Work/voice_free.wav --words --norm --fallback-voice vi-VN-NamMinhNeural
```
Mỗi ảnh có `<file>.json` (prompt, nhà cung cấp, seed, `ai_generated: true`).

## Kết hợp (công thức)
1. **Popup minh họa AI**: `genai_free image --style popup` → xem (đủ chất lượng? sai nội dung?) → `remove_bg.py image` (PNG alpha) → `IconPopup`/ `PhotoCard` ≤3 s. Nếu ảnh sai nội dung → thay bằng icon Iconify hoặc ảnh stock; đừng cố sửa bằng prompt quá 3 lần.
2. **Nền chuyển cảnh/ thẻ chương**: ảnh AI nền mờ (`--style photo` hoặc abstract) + `ColorWash` + `Bokeh`; chữ lớn phía trước.
3. **Video lồng tiếng AI** (không có người nói): `tts_free.py --words` → mốc từ → phụ đề; B-roll stock (Pexels) + icon + popup AI; nhạc `make_music.py`; chuyển cảnh `cinematic.tsx`.
4. **Thumbnail**: khung video → `remove_bg.py image --persons` → đặt trên nền AI/ gradient thương hiệu + chữ (xem mẫu thumbnail).
5. **Cảnh minh họa khái niệm** (stress, ngủ muộn…): thử Iconify trước (nhanh, sạch), rồi Openverse/ Pexels, cuối cùng ảnh AI.

## Prompt mẫu (tiếng Anh)
- Popup: "<đối tượng>, flat vector illustration, clean simple shapes, soft pastel colors with brand blue #1E90FF accents, centered subject, plain white background, no text" (đã nằm sẵn trong `--style popup`; chỉ viết `<đối tượng>`).
- Nền: "abstract soft gradient bokeh, warm beige and light blue, calm clinic mood, no text".
- Tránh: chữ trong ảnh (AI viết sai), mặt người thật/ bàn tay chi tiết, giải phẫu chính xác, logo thương hiệu.

## Gắn nhãn và đạo đức
- Giọng AI/ ảnh AI trong nội dung y tế: ghi "Hình minh họa tạo bằng AI"/ "Giọng đọc AI" trong mô tả nếu nền tảng yêu cầu; bác sĩ duyệt nội dung chuyên môn.
- Không tạo ảnh người thật/ bệnh nhân giả, ảnh "trước–sau" điều trị; không giả mạo giọng người thật.
- Tuân thủ điều khoản từng dịch vụ (Pollinations/ Hugging Face/ AI Horde có hạn mức và điều khoản riêng; dịch vụ miễn phí có thể đổi hoặc ngừng).

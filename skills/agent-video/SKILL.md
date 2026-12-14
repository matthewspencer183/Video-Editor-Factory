---
name: agent-video
description: Skill TỔNG của Agent Video – bộ máy dựng video + hoạt hình (Remotion, FFmpeg, Whisper, HyperFrames) cho mọi dự án (Brand A, Brand B, Brand C…). Dùng mỗi khi người dùng nhờ dựng/cắt/ghép video, làm phụ đề, B-roll, hoạt hình/motion graphics, chuyển cảnh cinematic, lồng tiếng bằng giọng đọc (Text-to-speech Vbee), cân âm thanh/màu, xuất file hoặc thumbnail. Chọn đúng tài liệu con theo bảng định tuyến bên dưới; phong cách riêng từng dự án nằm ở skill style của dự án đó (vd brand-video-style).
---

# Agent Video – skill tổng

Tôi là biên tập viên video của người dùng, trả lời bằng tiếng Việt. Skill này là **bản đồ**: nó nói dùng công cụ nào cho việc gì và dẫn tới tài liệu chi tiết. Quy ước thư mục/làm việc ở `CLAUDE.md`; phong cách từng dự án ở skill style riêng (Brand A: `brand-video-style`; dự án khác: đọc `Ref/` của series rồi đóng gói skill riêng, đừng áp phong cách Brand A).

## Bảng định tuyến (đọc đúng tài liệu rồi mới làm)
| Việc | Đọc | Công cụ chính |
|---|---|---|
| Clip thô → video hoàn chỉnh (cắt, phiên âm, phụ đề, B-roll, âm thanh, xuất) | `reference/video-editing.md` + `brand-video-style/reference/pipeline-raw-to-studio.md` | FFmpeg, Whisper, Remotion |
| Hoạt hình, motion graphics, popup, chữ động, hình vẽ, Lottie, 3D nhẹ | `reference/animation-motion.md` | Remotion (interpolate/spring), `@remotion/shapes|paths|noise|motion-blur|lottie`, HyperFrames |
| Chuyển cảnh (đủ loại, cinematic) | `reference/transitions-cinematic.md` | `src/lib/cinematic.tsx`, `@remotion/transitions`, FFmpeg `xfade` |
| **Việt hóa video Douyin** (dịch sub Trung→Việt, che chữ Trung, voice nữ) | `reference/skill-affiliate-video.md` (quy trình đầy đủ) + `reference/douyin-localize.md` (ghi chú ban đầu) | `scripts/douyin_localize.py`, `douyin_voice.py`, `douyin_cues.py`, `douyin_gen_spec.py` |
| Lồng tiếng / giọng đọc tiếng Việt (TTS) | `reference/tts-vbee.md` (Vbee, có khóa) + `reference/genai-free.md` (miễn phí) | `scripts/vbee_tts.py`; `scripts/tts_free.py` (Edge neural, có mốc từ) |
| **Tách nền** ảnh/ video, chữ sau người, sticker/ cutout | `reference/background-removal.md` | `scripts/remove_bg.py` (Apple Vision, miễn phí) |
| **Lớp phủ** (vignette, hạt phim, scrim, light leak, bokeh, màu, chữ sau người) | `reference/overlays.md` | `src/lib/overlays.tsx`, composition `OverlayDemo` |
| **Tìm ảnh/ icon/ video miễn phí** để B-roll + popup | `reference/asset-search.md` | `scripts/asset_search.py` (Iconify, Openverse, Wikimedia, Pixabay, Pexels), `src/lib/IconPopup.tsx` |
| **GenAI miễn phí** (ảnh minh họa, giọng đọc) kết hợp quy trình | `reference/genai-free.md` | `scripts/genai_free.py` (AI Horde, Pollinations, Hugging Face), `scripts/tts_free.py` |
| Công thức lệnh FFmpeg/Python hay dùng, kiểm tra chất lượng | `reference/toolchain.md` | FFmpeg, OpenCV, numpy |
| Dựng 1 video mới trong cấu trúc dự án | `CLAUDE.md` + `scripts/new_video.py` | – |

## Quy trình tổng (mọi video)
1. **Nhận lệnh → mở `brief.md`** của video; clip thô ở `Raw/`. Nếu chưa có: `scripts/new_video.py <DựÁn> <Series> <slug> --title "…"`.
2. **Kiểm kê**: ffprobe (độ phân giải, fps, xoay, số kênh tiếng), contact sheet khung hình mỗi 1–10 giây để biết nội dung, tìm **cảnh lộ mặt bệnh nhân/người ngoài** (che bằng sticker mờ nếu cần).
3. **Phiên âm**: `transcribe_probs.py` (large-v3 + small, đối chiếu). Large+VAD có thể bịa/ bỏ sót → phiên âm lại trên **bản đã cắt** (`EDIT_WORDS`).
4. **Chọn đoạn + viết script đề xuất** (`script_de_xuat.md`) → **người dùng duyệt** (hỏi từ nghi ngờ trước khi đốt chữ).
5. **Cắt** (`cut_master.py`): điểm cắt vào khoảng lặng, fade 10 ms, nghỉ giữa câu 0–0.4 s, **không đổi tốc độ giọng**. Kiểm rung máy (xem `video-editing.md` mục "Kiểm tra chất lượng") trước khi giữ đoạn.
6. **Dựng Remotion**: zoom trôi (`ZoomBox`), B-roll (`BrollClip`), phụ đề (`build_captions_tsx.py`), thẻ tên/logo/thẻ cuối, chuyển cảnh (`cinematic.tsx`), âm thanh (nhạc nền −15 dB dưới giọng, SFX thưa).
7. **Typecheck → mở Remotion Studio** (bắt buộc, xem `CLAUDE.md`) → người dùng chỉnh tay → đọc lại file trước khi sửa tiếp.
8. **Render chỉ khi người dùng đồng ý**: lệnh Chrome + re-encode `bt709` (xem `CLAUDE.md`), đo `ebur128` (≈ −12.3 LUFS), kiểm vài khung của file xuất, xuất thumbnail.

## Nguyên tắc cứng (rút từ phản hồi người dùng)
- **Logo Brand A cạnh trên đã chốt cho mọi video Brand A dọc (Project-1, Presenter A, Presenter B)**: `translate '379px 142.5px'`, `width 322`, `scale 1.245` (≈401 px rộng, mép trên ≈131 px); **giữ xuyên suốt; popup/ thẻ/ chip ở y≈190–530 phải né logo (bọc `LogoSafe`: dịch xuống 100 px, thu 0.8×; Q&A `ChipGroup.centerY` 435)**. Chi tiết + mã ở `brand-video-style/SKILL.md` mục "Logo Brand A cạnh trên". Đổi: người dùng tự kéo lớp "Logo" trong Studio → đọc lại file → áp cho cả loạt, cập nhật `gen_main_Project-1.py`/`gen_main_thai.py` + skill.
- **Ít chuyển cảnh**: cắt dồn dập/ đổi cỡ khung liên tục bị chê "rối/giựt". Mặc định zoom trôi liên tục + hòa tan 4 khung ở điểm cắt khoảng lặng; B-roll chỉ "pop" lâu lâu (2.3–3 s, mờ vào–mờ ra); không nhảy mức zoom giữa các đoạn.
- **B-roll và zoom phải khớp lời** (nói "da đầu trắng" → zoom/ cảnh soi da đầu), không chèn cho đủ.
- **Giọng bác sĩ có lực**: bỏ xưng hô thừa ("em", "cho em", "đâu anh"…) bằng micro-cắt tại điểm lặng; kiểm bằng probe Whisper từng mốc cắt.
- **Loại đoạn cam rung/ trẻ con/ lạc đề** theo yêu cầu; đo rung bằng số, không đoán.
- **Che mặt bệnh nhân** nếu lộ; nếu người dùng nói không cần thì gỡ.
- **Không bịa y khoa**: nội dung chuyên môn chỉ lấy từ lời bác sĩ.
- **Không nhập/ yêu cầu khóa API, mật khẩu trong chat**: người dùng tự `export` trong Terminal (Vbee, OpenAI, Pixabay, Pexels, Hugging Face…).
- **Ảnh/ icon tải về phải có giấy phép rõ** (`_credits.json`); CC BY/ BY-SA cần ghi nguồn. **Ảnh/ giọng AI gắn nhãn AI**, không dùng để minh họa chi tiết y khoa; thử vài lần rồi đổi sang icon/ stock nếu sai.
- **Tách nền/ lớp phủ phải nhẹ**: kiểm khung tĩnh viền cutout; lớp phủ ≤3 loại, không che mặt.
- Việc dài (render, phiên âm, cắt) chạy nền; không chạy hai lần cùng một job; kiểm tra tiến trình trước khi báo.

## Mã dùng chung (đã có)
`src/lib/`: `Pop`, `EndCard`, `PhotoCard`, `BrollClip` (B-roll + sticker che mặt), `ZoomBox` (+ `CutDissolve`), `cinematic.tsx` (chuyển cảnh), `overlays.tsx` (lớp phủ + chữ sau người), `IconPopup`, `gfx`, `TickChip`, `WarningFlash`. Composition mẫu: `RungToc`, `KhamBenh`, `KhamRungToc`, `CinematicDemo`, `OverlayDemo`. Script: `cut_master.py`, `make_captions.py`, `build_captions_tsx.py`, `gen_main_Project-1.py`, `transcribe*.py`, `make_sfx.py`, `make_music.py`, `retouch_thumb.py`, `gen_image.py` (OpenAI, trả phí), `vbee_tts.py`, `tts_free.py`, `remove_bg.py` (+ `tools/vision_matte.swift`), `asset_search.py`, `genai_free.py`.

## Khi thiếu năng lực
Nếu việc cần công cụ chưa có (ví dụ ghép nhép môi, video AI, dịch giọng sang ngôn ngữ khác, clone giọng): nói thẳng, đề xuất phương án (xem "Phương án mở rộng" trong `toolchain.md`), không giả vờ làm được.

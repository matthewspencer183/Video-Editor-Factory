---
name: medical-explainer
description: Quy trình tự động làm video hoạt hình giải thích y tế/nha khoa kiểu "chế tạo từng bộ phận" (vấn đề → bộ phận mới → tên → "Nhưng…"): nghiên cứu nguồn, viết kịch bản, storyboard minh họa, gen ảnh đồng bộ, tách lớp, dựng motion, giọng Việt, render 9:16. Dùng khi người dùng nhờ làm video hoạt hình y tế (implant, niềng răng, sâu răng, da, tóc…) hoặc nhắc "mẫu ngón tay", "Opuscar", "lemo-opuscar".
---

# medical-explainer (nền: `lemo-opuscar/` + Codex CLI)

Mẫu đã chạy: `lemo-opuscar/films/implant-viet/` (Implant, 19 câu, ~61 s, 1080×1920). Khuôn: `template/` cạnh file này.

## Flow
1. **Nghiên cứu** – `firecrawl_search` + `firecrawl_research_search_papers` (PubMed). Ghi nguồn vào `FACTS.md`. KHÔNG tự điền số liệu (tỷ lệ thành công, số tháng) – chỉ nói định tính ("thường vài tháng, tùy từng người") rồi đánh dấu **cần bác sĩ duyệt**.
2. **Kịch bản** `lines.json` – mỗi vấn đề 2 câu: "Nhưng … " rồi "Vì vậy, bạn cần … Đó chính là <tên>." Câu ngắn, 1 ý. 15–25 câu cho ~60 s. Kết bằng "hãy hỏi bác sĩ".
3. **Storyboard** – bảng: câu → bộ phận xuất hiện → sticker → camera → SFX. (Nằm trong `index.html`: `stickers()`, `camAt()`, `buildEV()`, `scene()`.)
4. **Ảnh đồng bộ** (đã chạy được) – 1 ảnh nền "chuẩn phong cách" (nền xanh #00FF00, phẳng, không viền) bằng `python3 core/image/gen_image.py … --out films/<tên>/gen --name base`; mọi ảnh sau dùng `--ref <ảnh chuẩn>` (biến thể thêm `--edit`). Bảng bộ phận: 1 ảnh, 4–6 vật rời nhau trên nền xanh. Ảnh Pixabay chỉ dùng nếu đồng nhất; ưu tiên gen từ ảnh mẫu.
   Cần `export PATH=$HOME/.javis/node/bin:$PATH` (Codex đã đăng nhập). Báo người dùng số ảnh trước khi gen.
5. **Tách lớp** – `.venv/bin/python -I tools/medical_extract.py whole in.png out.png` | `split in.png outdir tên1 tên2…` (trái→phải). Xem lại bằng ghép lên nền xanh dương.
6. **Giọng** – `core/tts/tts_zh.py lines.json voice --voice vi-VN-NamMinhNeural` (cần `ffmpeg` trong PATH; Edge hay trả NoAudioReceived chập chờn → lặp lệnh, cache giữ câu đã xong).
7. **Dựng** – copy `template/` vào `films/<tên>/`, sửa vị trí/ tỷ lệ bộ phận (toạ độ world = ảnh nền đã crop), camera, sticker. Xem: `node core/render/still.mjs films/<tên> t1 t2 … --size 1080x1920`.
8. **Âm thanh** – `node core/render/events.mjs films/<tên> --size 1080x1920` → `python mix.py` (voice + SFX từ `EV`).
9. **Render** – `node core/render/video.mjs films/<tên> --fps 30 --size 1080x1920 --out films/<tên>/out/video.mp4` rồi `sh core/render/mux.sh out/video.mp4 mix.wav out/final.mp4 30 0`.

## Lưu ý đã gặp
- Chạy lệnh Opuscar với PATH có `ffmpeg-full` và Node javis.
- Ảnh AI vẽ bộ phận không tự khớp tỷ lệ: đặt tay `scale` từng bộ phận (implant ~0.52, trụ nối 0.45, mão 0.95).
- Nội dung y tế: nguồn + bác sĩ duyệt trước khi đăng.


## Quy trình chốt cho series chỉnh nha (người dùng duyệt 2026-12-01)
- Nguồn element: code, gen AI (có `--ref` ảnh thật), hoặc ảnh/icon trong suốt có sẵn (Pixabay, Iconify). Khay/vật ôm răng dựng từ mặt nạ răng.
- Duyệt element TỪNG TẬP (gửi bảng element, chờ duyệt rồi mới làm lời đọc/motion). Duyệt y khoa SAU khi render motion của từng tập.
- Làm TUẦN TỰ từng clip; mỗi clip có `FEEDBACK.md` riêng. Lô 14–20 theo dõi ở `Projects/Video-Hoat-Hinh/Khung-Implant-21-Kich-Ban/Batch-14-20.md`.

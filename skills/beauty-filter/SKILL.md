---
name: beauty-filter
description: Filter làm mịn da / đẹp mặt kiểu TikTok "Beauty" cho video người nói (talking head) chạy ngay trên máy bằng scripts/beauty_filter.py – làm mịn tách tần số, sáng và đều màu da, ấm nhẹ, sáng mắt, bóng nhẹ; không làm nhòe mắt/môi/tóc. Dùng khi người dùng nhờ "làm mịn da", "đẹp mặt", "filter làm đẹp", "beauty filter như TikTok" cho clip thô, trước khi dựng/xuất.
---

# Beauty filter (kiểu TikTok)

Lệnh (chạy ở thư mục gốc):
```
.venv/bin/python -I scripts/beauty_filter.py <in.mp4> <out.mp4> [--preset natural|tiktok|strong] [--smooth 0..1] [--bright 0..1] [--warm 0..1] [--eyes 0..1] [--glow 0..1] [--start s] [--dur s] [--compare]
```
- `--preset`: `natural` nhẹ, `tiktok` (mặc định) mịn rõ + sáng da, `strong` rất mịn. Ghi đè từng thông số bằng `--smooth …`.
- `--compare`: xuất bản ghép Trước | Sau; luôn thử `--dur 3 --compare` trước, đưa người dùng duyệt rồi mới chạy cả clip.
- Chạy trên clip thô (`Raw/`) hoặc master, xuất vào `Work/`; clip đã làm đẹp thay cho clip gốc trong `edit_config.py` (SRC). Audio giữ nguyên (AAC 256k); video xuất `bt709/limited`, CRF 15. Tốc độ ≈ 6–10 khung/giây ở 1080×1920 (clip 60 s ≈ 3–5 phút).

## Cách hoạt động (để chỉnh khi cần)
1. Apple Vision (`scripts/tools/face_landmarks.swift` → `scripts/bin/face_landmarks`, tự biên dịch lần đầu, cần Xcode CLT) dò điểm mốc mặt trên khung thu nhỏ 540 px.
2. Dựng mặt nạ da: đường viền mặt + trán (nâng lông mày lên ~28% chiều cao mặt), trừ mắt, lông mày, môi; nhân thêm xác suất màu da (YCrCb) để không dính tóc/râu/áo; làm mượt theo thời gian (EMA 0.55) cho khỏi rung, mất mặt thì giữ mặt nạ cũ ≤12 khung rồi nhả.
3. Trong hộp bao mặt: bilateral 2 lượt + trả lại một phần chi tiết (0.15–0.30) cho khỏi "nhựa"; nâng L (LAB) vùng da, dịch b* ấm; tăng tương phản/độ sáng nhẹ trong mắt; glow nhẹ vùng sáng.

## Giới hạn / lưu ý
- Không thu nhỏ mặt, phóng mắt, gọt cằm (biến dạng lưới dễ méo nền/mép) – chủ ý, người nói chuyện cần mặt thật; muốn thêm thì phải dựng warp lưới riêng và duyệt trước.
- Nhiều người trong khung: hiện chỉ xử lý mặt lớn nhất mỗi khung.
- Mặt nghiêng mạnh/che tay/đeo kính tối: Vision có thể mất điểm mốc → khung đó giữ mặt nạ cũ; kiểm tra bằng `--compare`.
- Đừng đặt `--smooth 1` + `--bright > 0.6` cho da sẵn sáng: trán dễ cháy. Với thân tóc/râu rậm, giảm `--smooth` về 0.5–0.6.
- Đã kiểm trên `Projects/Personal-Branding/Ref/mau-01/mau-01.mp4` (90/90 khung dò được mặt, mắt/môi/tóc giữ nét).

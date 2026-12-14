# Tách nền (ảnh + video) – miễn phí, chạy trên máy

Công cụ: `scripts/remove_bg.py` → lõi `scripts/tools/vision_matte.swift` (Apple **Vision** framework, macOS 14+; máy này macOS 26.5, Apple Silicon). Không cần mạng, khóa hay tải model. Biên dịch tự động lần đầu (`swiftc`, cần Xcode Command Line Tools) thành `scripts/bin/vision_matte`. **Đã thử thật** trên khung và đoạn video khám bệnh: mép sạch, giữ được tóc/kính; laptop và áo bệnh nhân được coi là "tiền cảnh" ở chế độ mặc định, chế độ `--persons` chỉ giữ người.

## Lệnh
```bash
# Ảnh → PNG có alpha (kèm ảnh xem thử trên nền màu nếu có --bg)
.venv/bin/python -I scripts/remove_bg.py image in.jpg out.png [--persons] [--mask-only] [--bg "#DACEBB"]

# Video → WebM VP9 có alpha (+ .matte.mp4 mặt nạ xám); ProRes 4444 nếu --format mov
.venv/bin/python -I scripts/remove_bg.py video Work/master_video.mp4 Work/cutout.webm --persons --scale 0.5 --feather 1.5 [--start 20 --dur 5] [--grow -1] [--bg "#2BC47A"]
```
- `--persons`: chỉ người (nhanh, ổn định cho video người nói). Mặc định: người + vật thể tiền cảnh (laptop, tay, ly…).
- `--scale`: tỉ lệ khung đưa vào Vision (0.25–0.5 đủ; mặt nạ được phóng lại đúng cỡ video). Tốc độ thực đo: ~0.1–0.3 s/khung; 3 s video 1440×2560 ≈ 35 s tổng (kể cả mã hóa VP9).
- `--feather` làm mềm mép (px blur, mặc định 1.5); `--grow` âm (−1…−3) co mặt nạ để bớt viền sáng quanh tóc, dương nở thêm.
- `--format matte`: chỉ xuất mặt nạ xám (dùng với `alphamerge`/ mask riêng).
- Giữ **cùng fps, cùng khung (start/dur)** với video sẽ ghép; lệch một khung là viền "rung".
- Nên chạy nền (`run_in_background`) cho đoạn >10 s; **một job một lần**.

## Dùng trong Remotion
Chữ/ đồ họa nằm **sau người** (đã thử, ra đúng): nền = video gốc; trên nền đặt `TextBehindSubject` (`src/lib/overlays.tsx`):
```tsx
<OffthreadVideo src={staticFile(master)} trimBefore={a} muted style={…/* cùng zoom */} />
<TextBehindSubject cutoutSrc="p/…/Work/cutout.webm" cutoutTrimBefore={0} scale={1.5} origin="44% 62%"
  behind={<Interactive.P name="Chữ sau người" style={{…, fontSize: 230, color:'#fff'}}>LANG BEN</Interactive.P>} />
```
- Cutout dùng `<OffthreadVideo transparent>` (Remotion tách từng khung PNG có alpha; đã render được). **Zoom/ origin của cutout phải bằng của video nền**.
- Studio nặng với WebM alpha dài → dùng đoạn ngắn (≤ 8 s) hoặc `--scale 0.4`.
- Composition thử: `OverlayDemo` (đoạn cuối: chữ "LANG BEN" sau bác sĩ); file mẫu `Projects/Brand/Project-1/Videos/kham-benh/Work/demo_cutout.webm` (xóa được).

## Các cách dùng tách nền
1. **Chữ sau đầu** (kiểu poster/ hook): xem trên. Chữ ≥ 180 px, đặt ngang tầm đầu, người che một phần chữ.
2. **Đổi/ làm mờ nền**: nền mới (ảnh/ video/ gradient) bên dưới, cutout bên trên; hoặc làm mờ nền gốc `filter: blur(18px)` rồi đặt cutout nét lên (tách người khỏi tường/ biển báo phía sau).
3. **Sticker/ popup**: ảnh minh họa (AI, stock) → `image` → PNG alpha → `IconPopup` (`src/lib/IconPopup.tsx`) hoặc `PhotoCard`.
4. **Che mặt người ngoài**: lấy mặt nạ rồi làm mờ **vùng người** thay vì sticker cố định (đuổi theo chuyển động); `matte.mp4` làm `mask` hoặc `alphamerge` cho lớp làm mờ.
5. **Làm sạch video cho thumbnail**: `image --persons` khung đẹp → đặt lên nền thương hiệu `#E6E3DA` + chữ.
6. **Hiệu ứng "ra khỏi khung"**: cutout scale/ dịch ra ngoài viền với bóng đổ (`drop-shadow`).

## Giới hạn và mẹo
- Vision có thể nhận tay/ vật gần người là một khối; thử `--persons`; cảnh nhiều người cần kiểm từng khung (mặc định gộp tất cả tiền cảnh).
- Tóc mảnh/ kính trong suốt: viền mềm; tăng `--feather 2–3` hoặc chấp nhận.
- Nền rất tương phản/ chuyển động nhanh: kiểm 5–6 khung xem trước bằng `--bg`. Nếu hỏng, chạy lại với `--scale 0.75`.
- Video HDR/ HLG: tone-map về SDR trước khi tách để màu cutout khớp nền.
- Phương án mạnh hơn (chưa cài): RobustVideoMatting/ rembg (cần PyTorch/ onnxruntime, tải model). Chỉ cài khi Vision không đủ, và báo người dùng trước.

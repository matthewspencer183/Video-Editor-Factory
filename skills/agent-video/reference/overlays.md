# Lớp phủ (overlay)

Thư viện: `src/lib/overlays.tsx` (thuần CSS/SVG, hàm của khung, chạy Studio + render). Demo: composition **`OverlayDemo`** (Studio → Khuon-mau). Thứ tự lớp chuẩn (dưới → trên): video chính → cutout/ chữ sau người → **lớp phủ màu/ ánh sáng** → B-roll → logo → phụ đề → thẻ tên → thẻ cuối.

## Có sẵn
| Thành phần | Tác dụng | Giá trị khuyên dùng Brand A |
|---|---|---|
| `<Vignette strength size />` | tối bốn góc, dồn mắt vào giữa | 0.15–0.25 |
| `<FilmGrain opacity step size />` | hạt phim SVG, đổi hạt ~12 hình/giây | 0.03–0.06 |
| `<GradientScrim position height opacity />` | dải tối mềm đáy/ đầu để chữ trắng đọc rõ (thay hộp đen) | 0.25–0.4 |
| `<ColorWash preset opacity blend />` | phủ hai tông (tealOrange, warmFilm, coolClinic, rose, mono), blend `soft-light` | 0.2–0.4 (khung sáng thì `overlay`/ `multiply`) |
| `<LightSweep at dur angle />` | vệt sáng chéo quét qua (nhấn khoảnh khắc, bóng loáng) | 1 lần/ 10 s |
| `<Bokeh count color opacity />` | đốm sáng mờ trôi | nền tối/ thẻ cuối |
| `<Dust count />` | bụi/ hạt nhỏ lơ lửng trong ánh sáng | 0.3–0.5 |
| `<BlendVideo src blend opacity />` | footage lớp phủ nền đen (light leak, khói, hạt, bụi, lửa) trộn `screen` | tải ở Pixabay/ Pexels (xem `asset-search.md`) |
| `<TextBehindSubject cutoutSrc behind />` | chữ/ đồ họa SAU người (cần video tách nền) | xem `background-removal.md` |
| `<SafeZoneGuide />` | tô vùng UI che của Reels/TikTok/Shorts (trên 150, dưới 420, phải 120 px) | chỉ khi dựng, **gỡ trước render** |
| `<LetterboxBars progress />` (`cinematic.tsx`) | thanh đen điện ảnh | khoảnh khắc điện ảnh |
| Lớp phủ chuyển cảnh | `lightLeak`, `filmBurnCss`, `flash` trong `cinematic.tsx` | xem `transitions-cinematic.md` |

Cách dùng:
```tsx
<Sequence from={0} durationInFrames={total}>
  <Vignette strength={0.2} /><FilmGrain opacity={0.04} /><GradientScrim position="bottom" opacity={0.3} />
</Sequence>
<Sequence from={620} durationInFrames={60}><LightSweep dur={45} /></Sequence>
```
Tất cả `pointerEvents:none`; đặt SAU video và TRƯỚC phụ đề để chữ luôn sắc nét.

## Chế độ trộn (mix-blend-mode) – chọn đúng
- `screen`: ánh sáng/ lửa/ khói/ light leak trên nền đen (đen biến mất). Nền sáng → hầu như không thấy.
- `multiply`: bóng/ màu tối phủ lên nền sáng (trắng biến mất).
- `overlay`/ `soft-light`: tăng tương phản/ nhuộm màu tinh tế (hạt phim, ColorWash). Trên tường trắng gần như vô hình → tăng opacity hoặc dùng `normal` với alpha thấp.
- `plus-lighter`: cộng sáng (chớp). `color`/ `hue`: đổi màu giữ độ sáng.
Render headless Chrome hỗ trợ đủ; nếu mép "vỡ" thì thêm `isolation: isolate` ở lớp cha.

## Tạo lớp phủ riêng
1. **Gradient/ vệt**: `linear-gradient`/ `radial-gradient` theo khung (xem `LightSweep`).
2. **Hạt/ bụi/ bokeh**: sinh vị trí bằng `random('seed-i')` của Remotion, **không** `Math.random()`.
3. **Footage lớp phủ**: tải (Pixabay/ Pexels, tìm "light leak", "dust overlay", "film grain overlay", "bokeh", "smoke"), đặt `Broll/overlays/`, dùng `BlendVideo` (`screen`). Kiểm giấy phép trong `_credits.json`.
4. **Lớp phủ có hình dạng (mặt nạ)**: `clip-path`, `mask-image` (gradient/ SVG), hoặc **mặt nạ từ tách nền** (`matte.mp4`) để chỉ làm hiệu ứng lên người/ nền.
5. **Lớp màu đồng bộ giữa các clip**: `ColorWash` + `filter: contrast() saturate()` ở wrapper, hoặc cân màu thật bằng FFmpeg `curves` (xem `toolchain.md`).
6. **Chữ trên nền ảnh động**: nền mờ (`backdrop-filter: blur`) + scrim, không hộp đen.

## Luật Brand A
Nhẹ và sạch: không glitch/ scanline/ chromatic aberration; không phủ màu rực lên da mặt; không che mặt bác sĩ bằng scrim; lớp phủ ≤ 3 loại cùng lúc; kiểm khung tĩnh trước khi báo xong.

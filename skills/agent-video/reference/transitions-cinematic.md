# Chuyển cảnh cinematic

Nguyên tắc: **chuyển cảnh phục vụ nghĩa, không trang trí**. Cắt cứng là mặc định; hiệu ứng chỉ khi đổi chương/ đổi cảm xúc/ vào–ra B-roll/ thẻ cuối. Khung dọc 1080×1920, 30 fps. Brand A (xem `brand-video-style`): chỉ cắt cứng, mờ dần 0.3–0.5 s, dip trắng nhẹ; **không** wipe/slide/glitch/xoay.

## Thư viện đã có: `src/lib/cinematic.tsx` (thuần CSS, chạy Studio + render headless)
Dùng với `@remotion/transitions` (đã cài, đúng 4.0.541):
```tsx
import {TransitionSeries, linearTiming} from '@remotion/transitions';
import {whipPan, dipToBlack} from '../../lib/cinematic';
<TransitionSeries>
  <TransitionSeries.Sequence durationInFrames={90}><SceneA /></TransitionSeries.Sequence>
  <TransitionSeries.Transition presentation={whipPan({direction: 'left'})} timing={linearTiming({durationInFrames: 10})} />
  <TransitionSeries.Sequence durationInFrames={90}><SceneB /></TransitionSeries.Sequence>
</TransitionSeries>
```
Tổng thời lượng = tổng các Sequence − tổng các Transition (mỗi chuyển cảnh chồng lên hai cảnh). Xem demo đủ 17 kiểu: composition **`CinematicDemo`** (Studio, thư mục Khuon-mau); mã demo ở `src/compositions/CinematicDemo/Main.tsx`.

| Hàm | Cảm giác | Khung (30fps) | Dùng khi | Brand A |
|---|---|---|---|---|
| `dipToBlack()` / `dipToColor({color, hold})` | kết thúc/ đổi chương | 12–16 | trước thẻ cuối, đổi chủ đề lớn | dè dặt |
| `dipToWhite()` | nhẹ, sáng, sạch | 10–14 | vào/ra thẻ cuối, mở đầu ngày mới | ok |
| `flash()` | chớp theo beat | 5–8 | điểm nhấn nhạc, đổi ý nhanh | dè dặt |
| `whipPan({direction, blur})` | lia máy nhòe | 8–12 | quảng cáo, vlog, chuyển địa điểm | không |
| `zoomPunch({strength})` | phóng xuyên cảnh (cross zoom) | 10–14 | nhấn ý mạnh, "bùm" | dè dặt |
| `dollyReveal({amount})` | cảnh mới lùi ra từ gần | 16–20 | hé lộ, vào B-roll chi tiết | ok |
| `lightLeak({hue})` | vệt sáng ấm analog | 18–24 | cảm xúc, hồi tưởng, mở/ kết | ok |
| `filmBurnCss()` | cháy phim | 16–20 | hồi tưởng, kịch tính | không |
| `irisOpen({cx,cy})` | vòng tròn nở từ tâm | 14–18 | lấy nét chi tiết (soi da, sản phẩm) | ok |
| `spinZoom({degrees})` | xoay + phóng | 8–12 | teaser, nhạc beat | không |
| `glitch()` | RGB split + rung | 6–10 | tech/gaming | không |
| `pushParallax({direction})` | đẩy ngang có parallax + bóng | 12–16 | chuyển slide/chương | dè dặt |
| `<LetterboxBars progress>` | thanh đen 2.39:1 | 15–20 | khoảnh khắc điện ảnh (lớp phủ) | không |

`CINEMATIC` (cuối file) là registry tên → mô tả/ khung khuyên dùng.

## Có sẵn trong `@remotion/transitions` (import từ `@remotion/transitions/<tên>`)
`fade`, `slide`, `wipe`, `clockWipe`, `flip`, `cube`, `iris`, `none`… (CSS, dùng chắc chắn được). Nhóm **shader html-in-canvas** (`filmBurn`, `crossZoom`, `dreamyZoom`, `linearBlur`, `pushCut`, `blurSlide`, `zoomBlur`, `ripple`, `crosswarp`, `dissolve`, `swap`…) cần Chrome hỗ trợ html-in-canvas: **thử render một khung trước khi dùng** (chưa kiểm trong dự án này). Timing: `linearTiming({durationInFrames})` hoặc `springTiming({config, durationInFrames})` (mượt hơn, dùng cho dolly/zoom).

`@remotion/light-leaks` (đã cài): lớp `LightLeak` (đã deprecated, thay bằng effect `lightLeak()` từ `@remotion/effects/light-leak`) – dùng làm lớp phủ ngoài TransitionSeries khi cần vệt sáng thật.

## Chuyển cảnh trong một clip (không cần TransitionSeries)
- **Hòa tan điểm cắt**: `CutDissolve` (`src/lib/ZoomBox.tsx`) – đóng băng khung trước điểm cắt rồi mờ dần n=4 khung. Mặc định cho mọi jump cut cắt khoảng lặng.
- **B-roll**: `BrollClip` (fadeIn 9, fadeOut 6–8 khung).
- **Zoom**: `ZoomBox keys` – chuyển mức zoom mượt giữa mốc (ease sin), không bước nhảy.
- **Speed ramp**: Remotion `<OffthreadVideo playbackRate>` đổi tốc độ trong `Sequence` riêng, hoặc FFmpeg `setpts` (xem `toolchain.md`); chỉ dùng cho B-roll/ cảnh không có lời (người dùng yêu cầu **không đổi tốc độ giọng**).

## FFmpeg `xfade` (khi cần chuyển cảnh ngoài Remotion)
`ffmpeg -i a.mp4 -i b.mp4 -filter_complex "[0:v][1:v]xfade=transition=fadeblack:duration=0.5:offset=4.5,format=yuv420p[v];[0:a][1:a]acrossfade=d=0.5[a]" …`
Kiểu có sẵn (ffmpeg-full trên máy): fade, fadeblack, fadewhite, fadefast, fadeslow, fadegrays, dissolve, pixelize, radial, circleopen/close, circlecrop, rectcrop, distance, zoomin, wipe{left,right,up,down,tl,tr,bl,br}, slide{left,right,up,down}, smooth{left,right,up,down}, cover*/reveal*, hlslice/hrslice/vuslice/vdslice, hlwind/hrwind/vuwind/vdwind, hblur, squeezeh/squeezev, diag{tl,tr,bl,br}, vertopen/vertclose, horzopen/horzclose, và `custom` (expr).
`offset` = thời điểm bắt đầu chuyển cảnh trong clip đầu (= độ dài clip đầu − duration).

## Âm thanh đi kèm
whoosh/swish đặt **bắt đầu cùng chuyển cảnh**, dâng 0.2 s rồi tắt đúng điểm đổi; flash → pop ngắn; dip → hạ nhạc nhẹ; light leak → pad/ sweep. SFX do `make_sfx.py` tổng hợp (`public/sfx/`), đỉnh −9…−12 dBFS. Chuyển cảnh mạnh liên tiếp → mệt tai; tối đa ~1 chuyển cảnh mạnh/ 8–10 s.

## Chọn nhanh
- Đổi chương/ trước thẻ cuối → `dipToWhite` (Brand A) hoặc `dipToBlack`.
- Từ lời nói sang cận cảnh chi tiết → `irisOpen` hoặc `dollyReveal`.
- Cảm xúc/ kể chuyện → `lightLeak`.
- Nhịp nhạc nhanh/ teaser → `flash`, `zoomPunch`, `whipPan`.
- Không chắc → cắt cứng hoặc hòa tan 4 khung.

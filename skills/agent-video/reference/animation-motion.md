# Hoạt hình và motion graphics (Remotion + HyperFrames)

Mọi hoạt hình = **hàm của khung hiện tại** (`useCurrentFrame`), không dùng `setTimeout`/CSS animation/transition (render không bắt được). Thời gian tính bằng khung; 30 fps.

## 1. Nền tảng Remotion
- `useCurrentFrame()`, `useVideoConfig()`, `<Sequence from durationInFrames>` (khung bên trong tính từ 0), `<AbsoluteFill>`, `<Series>`, `<Freeze>`, `<Loop>`.
- `interpolate(f, [in…], [out…], {extrapolateLeft:'clamp', extrapolateRight:'clamp', easing})`; luôn **clamp**.
- `spring({frame, fps, config:{damping, stiffness, mass}, durationInFrames?})` → 0→1 có nảy; `damping 200` = không nảy (mượt), `12–18` = nảy vui, `stiffness 100–200`.
- `Easing`: `Easing.out(Easing.cubic)` vào cảnh (nhanh rồi chậm), `Easing.in` ra cảnh, `Easing.inOut(Easing.sin)` trôi, `Easing.bezier(.2,.8,.2,1)` kiểu "ease-out-expo". Dùng chung một vài easing để cả video cùng cá tính.
- Trong dự án: bọc hiệu ứng vào cảnh bằng `<Pop>` (mờ + trồi 4 khung); phần tử kéo thả được dùng `Interactive.P/Div` với **mọi style là literal** (không spread/biến/transform chuỗi; vị trí `translate:'100px 1262px'`; chữ là chuỗi literal; không `.map()` cho phụ đề).

## 2. 12 nguyên tắc hoạt hình áp dụng cho motion graphics
1. **Squash & stretch** → nảy nhẹ (`spring`) khi popup đáp xuống, không quá 8 % biến dạng.
2. **Anticipation** → lùi 2–4 khung trước khi lao tới/ phóng.
3. **Staging** → một ý chính mỗi khung, nền chữ đọc được; chữ ≥ 56 px trên 1080 px rộng.
4. **Straight-ahead/ pose-to-pose** → đặt mốc (keyframe) rõ rồi để nội suy.
5. **Follow-through & overlapping** → các phần tử vào lệch nhau 2–4 khung (stagger), không cùng lúc.
6. **Slow in/ slow out** → luôn có easing; không dùng tuyến tính (trừ xoay đều, thanh tiến độ).
7. **Arcs** → chuyển động theo cung (kết hợp x,y khác easing, hoặc `getPointAtLength` trên đường cong).
8. **Secondary action** → bóng đổ, vệt sáng, hạt nhỏ.
9. **Timing** → 0.2–0.4 s cho vào/ra (6–12 khung); giữ đọc được ≥ 0.8 s/ 4 từ.
10. **Exaggeration** → vừa phải; phong cách Brand A nhẹ (không nảy to, không xoay).
11. **Solid drawing** → hình có chiều sâu bằng bóng mềm nhất quán một hướng.
12. **Appeal** → bảng màu hạn chế, một font.

## 3. Thành phần hay dùng
- **Chữ động (kinetic typography)**: tách theo từ/ký tự, mỗi từ vào lệch 2–3 khung; nhấn từ khóa bằng đổi cỡ/màu; ưu tiên `translateY + opacity`. Phụ đề kiểu TikTok: `@remotion/captions` → `createTikTokStyleCaptions({captions, combineTokensWithinMilliseconds})` (đã cài) – dự án dùng cụm thủ công thay vì tự động vì tự chia "vụng".
- **Lower third / thẻ tên**: logo trắng + họ tên 800 + chức danh 600, hiện 0–2.7 s, biến mất bằng mờ 4 khung.
- **Popup icon/ cutout**: `IconPopup` (`src/lib/IconPopup.tsx`) – icon SVG tải bằng `asset_search.py` hoặc PNG tách nền (`remove_bg.py`), spring nảy nhẹ + nhãn chữ (xem `asset-search.md`, `background-removal.md`).
- **Lớp phủ ánh sáng/ màu/ hạt**: `src/lib/overlays.tsx` (xem `overlays.md`).
- **Popup**: chữ + hình xanh Brand A `#1E90FF`, quầng sáng trắng mềm, ≤3 s, vùng y≈135–500; popup ưu tiên ảnh thật (`PhotoCard`).
- **Phủ hết nền (full-screen graphic)**: nền trơn, ≤6 s, phụ đề vẫn chạy trên, ẩn logo nhỏ.
- **Đếm số/ thanh tiến độ/ biểu đồ**: `interpolate` giá trị + `Easing.out`; làm tròn khi hiển thị; biểu đồ SVG tự vẽ (`rect` chiều cao theo giá trị). Dùng skill `dataviz` khi làm biểu đồ.
- **Tạo hình**: `@remotion/shapes` (đã cài): `<Circle|Rect|Triangle|Star|Polygon|Pie|Heart|Arrow|Callout|Spark>` và `makeX()` trả về path SVG.
- **Vẽ nét (draw-on)**: `@remotion/paths` (đã cài) `evolvePath(progress, path)` → `strokeDasharray/strokeDashoffset`; `getLength`, `getPointAtLength` (cho chuyển động theo đường), `interpolatePaths` (biến hình giữa hai path), `getBoundingBox`.
- **Nhiễu/ hữu cơ**: `@remotion/noise` (đã cài) `noise2D(seed, x, y)`/`noise3D` để rung nhẹ, trôi lơ lửng, hạt.
- **Nhòe chuyển động**: `@remotion/motion-blur` (đã cài) `<CameraMotionBlur>`, `<Trail>`; nhòe CSS `filter: blur()` theo vận tốc cho whip/zoom (xem `cinematic.tsx`).
- **Mặt nạ/ reveal**: `clipPath: inset()/circle()/polygon()` theo tiến độ; `mask-image` gradient cho vệt quét; `mix-blend-mode: screen|multiply` cho ánh sáng/ bóng.
- **Parallax**: nhiều lớp (nền, giữa, trước) dịch với hệ số khác nhau theo khung; thêm zoom chậm 1.0→1.05.
- **Ken Burns** cho ảnh tĩnh: scale 1.0→1.1 + dịch nhẹ suốt cảnh (`PhotoCard`, `BrollClip`).
- **Hạt/ confetti/ bokeh**: sinh vị trí bằng hàm giả ngẫu nhiên theo chỉ số (`Math.sin(i*127.1)*43758.5453` lấy phần thập phân) — **không** `Math.random()` (mỗi khung ra khác nhau). Dùng `random('seed')` của Remotion.
- **Hiển thị âm thanh**: `@remotion/media-utils` `useAudioData`, `visualizeAudio` → thanh sóng nhạc/ giọng.
- **Ảnh AI cho popup**: `scripts/gen_image.py` (khóa OpenAI người dùng tự đặt); chưa có thì popup chữ/ hình vẽ dự phòng.

## 4. Lottie, 3D, nâng cao (chưa cài – cài khi cần, đúng cùng phiên bản)
- **Lottie** (After Effects/ LottieFiles): `npm i --save-exact @remotion/lottie@4.0.541`; `<Lottie animationData>` + `delayRender`. Nguồn: LottieFiles (kiểm giấy phép).
- **3D**: `@remotion/three@4.0.541` + `three` + `@react-three/fiber`; dùng cho logo xoay/ sản phẩm; render chậm.
- **GIF/ WebP động**: `@remotion/gif`. **Rive**: `@remotion/rive`.
- **Nhân vật 2D/ explainer**: dựng bằng SVG nhiều lớp (đầu, thân, tay) + `interpolate` xoay quanh khớp (`transformOrigin`), chớp mắt chu kỳ 90–120 khung, môi nhép theo âm lượng (`visualizeAudio` → độ mở miệng); hoặc nhập Lottie/ Rive. Chưa có công cụ ghép nhép tự động — nói thẳng khi được hỏi.
- **Whiteboard/ vẽ tay**: path nét + `evolvePath`, thêm cây bút đi theo `getPointAtLength`.
- **Số hóa dữ liệu/ infographic**: lưới SVG, từng phần tử vào lệch 3 khung, nhấn bằng màu đỏ `#E03030`/ vàng `#FFD21F` chỉ cho ý lật.

## 5. HyperFrames (HTML → video, đã cài `hyperframes`)
Dùng khi người dùng muốn dựng bằng HTML/CSS/GSAP thay vì React. `npx hyperframes init <tên>` (tạo dự án) → `preview` (Studio cổng 3002) → `lint` → `render -o out.mp4`; `audio` đo onset/đỉnh âm; `normalize-audio` cân LUFS theo mẫu; `doctor` kiểm môi trường; cần Node ≥ 22 (Node của dự án ở `~/.javis/node/bin` – kiểm phiên bản). Dự án Brand A chuẩn là **Remotion**; HyperFrames chỉ dùng cho yêu cầu riêng/ thử nghiệm.

## 6. Quy trình làm một hoạt hình mới
1. Mô tả ý bằng một câu + thời lượng + lúc xuất hiện theo lời (lấy mốc từ `captions.json`).
2. Phác kịch bản khung: vào (6–10 khung) → giữ → ra (4–8 khung).
3. Viết component trong `src/compositions/<Video>/graphics.tsx`, **style literal**, đặt tên `name=` cho từng lớp để Timeline đọc được.
4. Đăng ký `<Sequence name from durationInFrames>` literal trong `Main.tsx`; thêm SFX (pop/swish) đúng khung vào.
5. `npm run typecheck` → Studio → `still` kiểm khung vào/ giữa/ ra → chỉnh.
6. Luật Brand A: không emoji, không nền hộp đen sau chữ, không viền chữ dày, không glitch; nội dung chuyên môn chỉ từ lời bác sĩ.

# Kỹ năng dựng video (đầy đủ) – Agent Video

Mọi mục dưới đây đã dùng thật trong dự án hoặc là chuẩn nghề; mục nào rút từ phản hồi người dùng có ghi "(người dùng)".

## 1. Chiến lược nội dung
- **Hook 0–3 giây**: câu/mệnh đề gây tranh cãi hoặc câu hỏi niềm tin ("Ờ, bây giờ nó không mọc lại đâu"). Vào lời ngay khung đầu, không intro/ đếm ngược.
- **Cấu trúc ngắn**: hook → bối cảnh (ai, vấn đề) → khám/giải thích → lật ý → giải pháp → câu chốt đáng nhớ/ CTA nhẹ. 40–80 s cho Reels/TikTok/Shorts; câu đùa chất lượng và controversy giữ người xem.
- **Chắt lọc từ clip dài**: phiên âm → đọc hết → chọn câu **sắc, tự đứng được, không xưng hô thừa** → viết `script_de_xuat.md` (bảng mốc, lời, vai trò, đoạn đã bỏ, broll gợi ý, từ nghi ngờ) → người dùng duyệt rồi mới cắt. Không giữ đoạn nặng chuyên môn khó hiểu hoặc chưa chắc đúng (người dùng: "script gọn hơn và bén hơn").
- **Ghép nhiều clip**: nối thành một nguồn (`Work/joined.mov`, 1440×2560, 30 fps) rồi cắt như một clip; nhớ offset khung từng clip.

## 2. Phiên âm và chữ
- Whisper: `large-v3` + `small`; large+VAD có thể **bịa** ("subscribe cho kênh…") hoặc **bỏ sót** 25–40 s lời. Luôn đối chiếu số từ; chỗ hỏng dùng small hoặc large không VAD trên đoạn riêng bắt đầu ngay chỗ có tiếng.
- Mốc từ Whisper bị nhòe quanh chỗ nghỉ (±0.2–1 s): **chọn điểm cắt theo mức âm thanh**, không theo mốc từ.
- **Sau khi cắt, phiên âm lại trên `voice_cut.wav`** (biến `EDIT_WORDS`) để có mốc từ đúng trục dựng; sửa chữ theo chỉ số từ trong `Work/make_edit_words.py`; Whisper hay bỏ các từ cuối/khẽ ("kháng nấm") → kiểm bằng đường bao năng lượng rồi chèn tay.
- Hỏi người dùng trước khi đốt chữ về mọi từ nghi ngờ (xác suất thấp, hai model nghe khác nhau, thuật ngữ y khoa).
- Phụ đề: cụm 2–4 từ chia **thủ công theo ý nghĩa** (script kiểm khớp 100% từ), dòng phụ nhỏ + dòng nhấn IN HOA (Inter 500/800), trắng + bóng mềm, không viền/ không nền; không đè lên mặt (dời bằng `HOOK_YB`/`BODY_YB`).

## 3. Cắt (jump cut, nhịp, điểm cắt sạch)
- **Điểm cắt vào khoảng lặng** (đường bao 10 ms, −50 dB, ≥0.12 s), fade 10 ms hai đầu, mốc trên lưới 1/30 s. Nghỉ giữa câu >0.6 s rút còn ~0.4 s; giữ kết câu, nhịp hít trước câu kết. **Không đổi tốc độ giọng.**
- **Micro-cắt bỏ một từ** (xưng hô "em/anh/bạn", "ờ/ừm"): tìm hai chỗ lõm năng lượng trước/sau từ; **kiểm bằng probe**: cắt đoạn thô [a,b] ra rồi cho Whisper nghe ở nhiều b khác nhau, xem từ nào còn/mất (script thử ở scratchpad; lấy mẫu `probe.py`: thêm 0.3 s im lặng hai đầu, large-v3 không VAD). Nếu không tách sạch → giữ từ, báo người dùng.
- Cắt giữa hai người nói liền nhau (không có lặng) rất dễ lẹm: ưu tiên bắt đầu ở đầu câu sau chỗ nghỉ, bỏ câu hỏi của người kia.
- **Che jump cut** (người dùng ghét "giựt cảnh"): (a) zoom trôi liên tục không nhảy bước; (b) `CutDissolve` hòa tan 4 khung (đóng băng khung cuối rồi mờ dần); (c) B-roll che mối cắt; (d) đổi mức zoom chỉ ở điểm đổi take lớn. Cắt dồn dập + đổi cỡ khung mỗi 3–5 s = rối.
- Loại cắt: **jump cut** (cùng cảnh, bỏ khoảng lặng), **cutaway** (B-roll đè lên tiếng), **J-cut** (tiếng cảnh sau vào trước hình), **L-cut** (tiếng cảnh trước kéo qua hình sau), **match cut** (cùng hình dạng/ chuyển động ở hai cảnh), **smash cut** (cắt gắt đổi cảm xúc), **cắt theo beat** nhạc.

## 4. B-roll
- Chèn **khớp lời** (nang tóc → cảnh rẽ tóc; giặt đồ → cảnh liên quan), 2.3–3 s, mờ vào 0.3 s + mờ ra 0.2 s, tiếng gốc vẫn chạy; không quá ~20–25 % thời lượng.
- Chọn đoạn broll bằng contact sheet 1 khung/giây; **kiểm lộ mặt** (người ngoài/ bệnh nhân) từng giây định dùng. Che bằng `BlurSticker`/`Interactive.Div backdropFilter: blur(42px)`; sticker không đuổi theo chuyển động → chọn đoạn tĩnh hoặc tách nhiều Sequence. Nếu người dùng nói không cần che thì gỡ.
- Broll 4K HEVC → **proxy 1080×1920 h264** (`Work/broll/`) cho Studio mượt.
- Cảnh "đưa bệnh nhân đi" để **cuối** làm outro (không lời); bỏ cảnh trẻ con/ lố (người dùng).

## 5. Khung hình, zoom, tái dựng khung
- 9:16, 1080×1920 (master 1440×2560), 30 fps, H.264. Nguồn 4K dọc có metadata xoay −90: ffmpeg tự xoay trước filter.
- Mặt bác sĩ phải to: zoom 1.45–1.7× quanh mặt (`o0:[44,62]` kiểu "tâm mặt hơi thấp" để chừa chỗ chữ), bệnh nhân bị đẩy ra rìa; sửa `keys` của `ZoomBox` để đổi mức.
- Hook zoom "soi" vào chi tiết khi lời nhắc tới chi tiết (da đầu); sau đó lùi ra mặt.
- Chừa ~0.36H phía trên đầu cho logo/popup.

## 6. Âm thanh
- Giọng: `loudnorm=I=-13` → `alimiter` đỉnh −5 dBFS (≈ −15.4 LUFS) rồi **dual-mono stereo** (Remotion hạ mono 3 dB). Bản trộn cuối ≈ **−12.3 LUFS** (chấp nhận −12.5…−12.8), đỉnh < −1.5 dBFS; đo `ebur128=peak=true`.
- Nhạc nền thấp hơn giọng ≈15 dB, fade vào 1 s, tắt dần ở thẻ cuối; nhạc <60 s thì `<Audio loop>`.
- SFX thưa (pop khi popup quan trọng, swish khi vào B-roll, whoosh khớp chuyển cảnh mạnh); đỉnh −9…−12 dBFS. Không click mỗi cụm phụ đề.
- Làm sạch: `highpass=80`, `afftdn` hoặc `arnndn` cho ồn nền; **cổng nhiễu** nếu nền không ổn; ducking nhạc dưới giọng bằng `sidechaincompress` khi nhạc có lời.
- Lồng tiếng giọng đọc: xem `tts-vbee.md`.

## 7. Màu và nhiều góc máy
- Cam HLG/HDR → tone-map SDR bt709 (`zscale`+`tonemap` hoặc `libplacebo`); cân hai góc bằng `curves` theo kênh dựa trên **da mặt + áo blouse + tường/bàn** ở ≥10 mốc; vùng tường/bàn lệch dùng mặt nạ riêng.
- Canh góc phụ theo âm thanh: GCC-PHAT 16 kHz, kiểm ≥5 cửa sổ 20 s xem có trôi; trim cam phụ theo giây (`t + OFFSET2`).
- Xuất `limited/bt709`, `yuv420p`.

## 8. Kiểm tra chất lượng (làm trước khi báo xong)
- **Đo rung máy** trước khi giữ đoạn: ước lượng dịch toàn cục từng cặp khung (OpenCV `phaseCorrelate` trên vùng tường tĩnh, thu nhỏ 270×480). Ngưỡng tham khảo: đoạn ổn rms ≈ 0.01–0.02 px, đoạn rung ≈ 1.2 px (đã gặp). Đoạn rung + zoom 1.6× = hỏng → bỏ/ thay.
- `ffprobe` file xuất: 1080×1920, 30 fps, bt709, thời lượng; `ebur128`.
- Xem khung tĩnh tại: khung đầu (hook + thẻ tên), mỗi điểm cắt, mỗi B-roll, khung cuối (thẻ cuối). `npx remotion still … --frame=N` hoặc render nhỏ `--scale=0.3` rồi `ffmpeg select`.
- Phụ đề: không đè mặt, không tràn khung, đúng từ đã chốt.
- Nghe lại bằng tai nếu có thể (tôi không nghe được): báo rõ "chưa nghe lại" nếu chưa.

## 9. Xuất và giao
- Render vào `Work/`, bản cuối re-encode vào `Output/` đặt tên `Presenter A - <Tên>.mp4`; thumbnail `Thumbnail_<Tên>.png` (khung từ video + logo + 3 dòng chữ, theo mẫu thumbnail Presenter A: 2 dòng thường + 1 dòng đậm, bác sĩ nhìn camera, không nhắm mắt).
- Báo cáo ngắn: file, thời lượng, LUFS, điều đã sửa, điều chưa chắc.
- Chỉ render khi người dùng đồng ý (trừ khi họ yêu cầu xuất).

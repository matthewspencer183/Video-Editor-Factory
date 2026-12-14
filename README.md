# Xưởng Sản Xuất VIDEO (Video Editor Factory) v0.1.0

Ứng dụng chạy trên máy bạn: nghiên cứu video, viết kịch bản, tạo giọng, dựng video từ source thật hoặc hoạt hình bằng code. Không có máy chủ của tác giả, file nằm ở `~/VideoFactory`.

## Cài và chạy

```bash
git clone https://github.com/matthewspencer183/Video-Editor-Factory.git
cd Video-Editor-Factory
./install.sh     # cài ffmpeg, yt-dlp, whisper-cpp + model, node, Remotion, edge-tts, Blender (tuỳ chọn)
./start.sh       # mở http://127.0.0.1:7860
```

Trang **Công cụ** báo công cụ nào còn thiếu và có nút Cài. Đã kiểm chứng trên macOS; Linux có script nhưng chưa thử; Windows chưa hỗ trợ.

## Cái gì chạy offline, cái gì cần khoá

| Chức năng | Cần |
|---|---|
| Xử lý source (cắt lặng, khử ồn, tăng sáng, làm mịn, nét), dựng thô, chuyển cảnh, SFX, phụ đề, hoạt hình Remotion, giọng Edge TTS | không cần khoá |
| Tải video từ link | yt-dlp (một số nền tảng đòi cookies) |
| AI viết kịch bản, dịch phụ đề, cộng sự, quy trình | khoá API của 1 nhà cung cấp (Anthropic, OpenAI, Gemini, OpenRouter, Groq, DeepSeek) hoặc Ollama chạy local |
| Video Gen AI | khoá fal.ai (trả phí; chưa kiểm chứng bằng khoá thật) |

Khoá lưu ở `~/.videofactory/config.json` (chmod 600), không bao giờ nằm trong repo.

## Nguồn của nội dung mẫu

- **Prompt**: đồng bộ từ [f/prompts.chat](https://github.com/f/prompts.chat), lọc phần liên quan video/nội dung. Kiểm tra giấy phép từng prompt trước khi dùng thương mại.
- **Kỹ năng**: 3 skill đi kèm repo; nhập thêm từ bất kỳ repo GitHub nào (gợi ý [anthropics/skills](https://github.com/anthropics/skills)).
- **Template kịch bản**: 6 công thức cấu trúc do tác giả viết, không trích từ video cụ thể nào. Template từ video thật: dùng trang Nghiên cứu rồi "Lưu thành template".
- Công cụ: [yt-dlp](https://github.com/yt-dlp/yt-dlp), [whisper.cpp](https://github.com/ggml-org/whisper.cpp), [Remotion](https://www.remotion.dev) (xem giấy phép Remotion nếu dùng thương mại trong công ty), ffmpeg, Blender, edge-tts.

## Giới hạn đã biết

- Cắt đoạn lặng có; cắt từng từ đệm "ờ, ừm" chưa có.
- Làm mịn da là bộ lọc toàn khung, không nhận diện mặt.
- Chỉ giao diện tiếng Việt.

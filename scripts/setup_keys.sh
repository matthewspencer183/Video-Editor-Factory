#!/bin/bash
# Nhập khóa API vào ~/.zshrc – chạy TRONG TERMINAL của bạn (không chạy trong chat).
# Mỗi khóa dán vào ô nhắc (gõ/dán sẽ KHÔNG hiện chữ), Enter để xác nhận, để trống rồi Enter = bỏ qua khóa đó.
# Script ghi dòng `export TÊN="…"` vào ~/.zshrc (thay dòng cũ nếu đã có), không in khóa ra màn hình.
set -u
RC="$HOME/.zshrc"
touch "$RC"

ask() {
  local name="$1" hint="$2" val
  echo
  echo "── $name ──"
  echo "$hint"
  printf "Dán khóa rồi Enter (để trống = bỏ qua): "
  IFS= read -rs val
  echo
  if [ -z "$val" ]; then
    echo "→ bỏ qua $name"
    return
  fi
  # loại khoảng trắng/ dấu nháy thừa
  val="$(printf '%s' "$val" | tr -d '[:space:]"'"'")"
  # xóa dòng export cũ của biến này rồi thêm dòng mới
  grep -v "^export $name=" "$RC" > "$RC.tmp" && mv "$RC.tmp" "$RC"
  printf 'export %s="%s"\n' "$name" "$val" >> "$RC"
  echo "→ đã lưu $name vào ~/.zshrc (${#val} ký tự)"
}

echo "Cài khóa cho công cụ tìm ảnh/ icon/ video. Chỉ cần cho nguồn bạn định dùng."
ask PIXABAY_API_KEY "Pixabay: đăng nhập https://pixabay.com/api/docs/ – khóa nằm ở mục tham số 'key'."
ask PEXELS_API_KEY  "Pexels : đăng nhập https://www.pexels.com/api/ – bấm 'Your API Key'."
ask HF_TOKEN        "Hugging Face (tùy chọn, ảnh AI FLUX miễn phí): https://huggingface.co/settings/tokens – tạo token loại 'Read'."

echo
echo "Xong. Đóng và mở lại ứng dụng Claude (hoặc phiên làm việc) để các khóa có hiệu lực."
echo "Khóa đã lưu: $(grep -E '^export (PIXABAY_API_KEY|PEXELS_API_KEY|HF_TOKEN)=' "$RC" | sed -E 's/^export ([A-Z_]+)=.*/\1/' | tr '\n' ' ')"

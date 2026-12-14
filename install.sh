#!/usr/bin/env bash
# Video Editor Factory - cài tự động mọi thứ cần thiết (macOS / Linux)
set -e
cd "$(dirname "$0")"
say(){ printf "\n\033[1;35m==> %s\033[0m\n" "$*"; }
have(){ command -v "$1" >/dev/null 2>&1; }
OS=$(uname -s)

if [ "$OS" = "Darwin" ]; then
  if ! have brew; then say "Cài Homebrew"; /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"; eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null || /usr/local/bin/brew shellenv)"; fi
  say "Cài ffmpeg, yt-dlp, whisper-cpp, node, python"
  for p in ffmpeg yt-dlp whisper-cpp node python@3; do brew list "$p" >/dev/null 2>&1 || brew install "$p"; done
  if [ ! -d /Applications/Blender.app ] && ! have blender; then say "Cài Blender (tuỳ chọn, ~300MB)"; brew install --cask blender || echo "Bỏ qua Blender (cài tay sau cũng được)"; fi
elif have apt-get; then
  say "Cài gói hệ thống (cần sudo)"
  sudo apt-get update && sudo apt-get install -y ffmpeg python3 python3-pip nodejs npm curl build-essential cmake git
  have yt-dlp || sudo curl -fsSL https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp -o /usr/local/bin/yt-dlp && sudo chmod +x /usr/local/bin/yt-dlp
  if ! have whisper-cli; then say "Build whisper.cpp"; git clone --depth 1 https://github.com/ggml-org/whisper.cpp /tmp/whisper.cpp && (cd /tmp/whisper.cpp && cmake -B build && cmake --build build -j --config Release && sudo cp build/bin/whisper-cli /usr/local/bin/); fi
  have blender || sudo apt-get install -y blender || true
else
  echo "Hệ điều hành chưa hỗ trợ tự động. Cài tay: ffmpeg, yt-dlp, whisper-cli, node 20+."; exit 1
fi

say "Cài Remotion và thư viện (npm install)"
npm install --no-audit --no-fund

say "Tạo môi trường Python và cài edge-tts (giọng đọc Việt miễn phí)"
python3 -m venv .venv && ./.venv/bin/pip install -q edge-tts

say "Tải model Whisper (small, ~470MB)"
mkdir -p "$HOME/.videofactory/models"
M="$HOME/.videofactory/models/ggml-small.bin"
[ -s "$M" ] || [ -s "$HOME/.cache/whisper-cpp/ggml-small.bin" ] || curl -L --fail -o "$M" https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin

say "Kiểm tra"
python3 - <<'PY'
import json,subprocess,sys
sys.path.insert(0,'.')
import importlib.util
s=importlib.util.spec_from_file_location('vf','server.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
bad=[k for k,v in m.doctor().items() if v['need'] and not v['ok']]
print('Thiếu:',bad) if bad else print('Mọi thứ đã sẵn sàng.')
PY
say "Xong. Chạy ./start.sh để mở Xưởng Video"

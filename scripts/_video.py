"""Đường dẫn + cấu hình theo TỪNG VIDEO, dùng chung cho các script trong scripts/.

Chọn video bằng biến môi trường VIDEO_DIR (đường dẫn từ thư mục gốc dự án), ví dụ:
  VIDEO_DIR=Projects/Brand/Videos/example .venv/bin/python -I scripts/cut_master.py

Mỗi video có: Raw/ Ref/ Output/ Work/ và edit_config.py (SRC, SEGS, CROP, FIX_AT, PHRASES, COMPOSITION_DIR).
Dùng trong script:  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)));  from _video import VIDEO, W, cfg
"""
import importlib.util, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_d = os.environ.get("VIDEO_DIR")
if not _d:
    sys.exit("Thiếu VIDEO_DIR. Ví dụ: VIDEO_DIR=Projects/Brand/Videos/example .venv/bin/python -I scripts/<script>.py")
VIDEO = Path(_d) if Path(_d).is_absolute() else ROOT / _d
if not VIDEO.is_dir():
    sys.exit(f"Không thấy thư mục video: {VIDEO}")
RAW, WORK, OUT = VIDEO / "Raw", VIDEO / "Work", VIDEO / "Output"
WORK.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)
W = str(WORK) + "/"            # tiền tố đường dẫn Work/ (có dấu "/" cuối)


def _load_cfg():
    p = VIDEO / "edit_config.py"
    if not p.exists():
        return None
    spec = importlib.util.spec_from_file_location("edit_config", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


cfg = _load_cfg()

#!/usr/bin/env python
"""Retouch nhẹ frame thumbnail: làm mịn da (chỉ vùng da mặt, giữ nét mắt/mày/môi/tóc) + kéo sáng nhẹ.
Chạy: .venv/bin/python -I scripts/retouch_thumb.py <in.png> <out.png> [cx cy rx ry [ấm]]
Mặc định = ellipse mặt của video mẫu (frame 1080x1920): tâm (552,765), bán kính (178,235), ấm 1.0. Video khác: truyền cx cy rx ry; ấm=0 để không thêm hồng (da đã đỏ)."""
import sys, numpy as np, cv2

src, dst = sys.argv[1], sys.argv[2]
# tuỳ chọn: cx cy rx ry của ellipse mặt (mặc định cho video Rụng tóc)
FC = [float(v) for v in sys.argv[3:7]] if len(sys.argv) >= 7 else [552, 765, 178, 235]
CX, CY, RX, RY = (int(v) for v in sys.argv[3:7]) if len(sys.argv) >= 7 else (552, 765, 178, 235)
WARM = float(sys.argv[7]) if len(sys.argv) >= 8 else 1.0
img = cv2.imread(src)                                   # BGR uint8
H, W = img.shape[:2]
f = img.astype(np.float32)

# --- mask da mặt: ellipse mềm × lọc màu da (YCrCb) ---
ell = np.zeros((H, W), np.float32)
cv2.ellipse(ell, (CX, CY), (RX, RY), 0, 0, 360, 1.0, -1)
ell = cv2.GaussianBlur(ell, (0, 0), 28)
ycc = cv2.cvtColor(img, cv2.COLOR_BGR2YCrCb)
Y, Cr, Cb = ycc[..., 0], ycc[..., 1], ycc[..., 2]
skin = ((Cr > 133) & (Cr < 175) & (Cb > 75) & (Cb < 130) & (Y > 70)).astype(np.float32)
skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
skin = cv2.GaussianBlur(skin, (0, 0), 3)
# loại môi (đỏ đậm) để môi giữ nguyên độ nét/màu
lip = ((Cr > 160) & (Y < 175)).astype(np.float32)
lip = cv2.GaussianBlur(cv2.dilate(lip, np.ones((7, 7), np.uint8)), (0, 0), 4)
S = np.clip(ell * skin * (1 - lip), 0, 1)

# --- làm mịn: bilateral giữ cạnh + trả lại một phần chi tiết để da không bị "nhựa" ---
sm = cv2.bilateralFilter(img, d=0, sigmaColor=34, sigmaSpace=9).astype(np.float32)
sm = cv2.bilateralFilter(sm.astype(np.uint8), d=0, sigmaColor=26, sigmaSpace=5).astype(np.float32)
sm = cv2.bilateralFilter(sm.astype(np.uint8), d=0, sigmaColor=22, sigmaSpace=7).astype(np.float32)
detail = f - cv2.GaussianBlur(f, (0, 0), 1.6)
smooth = sm + 0.18 * detail
a = (0.90 * S)[..., None]
out = f * (1 - a) + smooth * a

# --- kéo sáng nhẹ (trong LAB, chỉ kênh L), mặt sáng hơn nền một chút ---
lab = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
L = lab[..., 0] / 255.0
L = np.power(L, 0.86)                                   # gamma sáng đều, giữ vùng sáng không cháy
L = L + 0.045 * (1 - L)                                 # nâng bóng nhẹ
face_glow = cv2.GaussianBlur(ell, (0, 0), 20)
L = L + 0.07 * face_glow * (1 - L)                     # mặt sáng thêm một chút
lab[..., 0] = np.clip(L * 255, 0, 255)
# ấm da rất nhẹ + hồng hào nhẹ
lab[..., 1] += 1.6 * WARM * S
lab[..., 2] += 1.8 * WARM * S
out = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
cv2.imwrite(dst, out)
print("ok", dst)

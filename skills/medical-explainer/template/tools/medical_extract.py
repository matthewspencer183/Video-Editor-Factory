"""Chroma-green sheet -> transparent PNG layers.
  python medical_extract.py whole  in.png out.png            (one layer, tight crop kept at full canvas size if --keep)
  python medical_extract.py split  in.png outdir name1 name2 ...   (connected components left->right, named in order)
Prints x,y,w,h of every layer in source pixels (the layout anchors)."""
import sys, json, numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi

def key(path):
    im = np.array(Image.open(path).convert('RGB')).astype(np.float32)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    gd = g - np.maximum(r, b)                      # green dominance
    a = np.clip(1 - (gd - 40) / 90, 0, 1)          # soft edge
    a = cv2.GaussianBlur(a, (0, 0), 0.6)
    spill = np.clip(gd, 0, None) * (a > 0)         # despill: pull green down to the other channels
    g2 = np.where(a > 0, g - np.clip(gd * 0.9, 0, None) * (a < 1), g)
    out = np.dstack([r, np.minimum(g, np.maximum(r, b) + 8) if True else g2, b, a * 255]).astype(np.uint8)
    return out

def save(arr, path, crop=True):
    a = arr[..., 3]
    ys, xs = np.where(a > 8)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    Image.fromarray(arr[y0:y1, x0:x1], 'RGBA').save(path)
    return [int(x0), int(y0), int(x1 - x0), int(y1 - y0)]

mode = sys.argv[1]
if mode == 'whole':
    arr = key(sys.argv[2]); print(json.dumps(save(arr, sys.argv[3])))
else:
    arr = key(sys.argv[2]); out = sys.argv[3]; names = sys.argv[4:]
    mask = arr[..., 3] > 40
    mask = ndi.binary_closing(mask, iterations=3)
    lab, n = ndi.label(mask)
    objs = ndi.find_objects(lab)
    items = sorted([(o[1].start, i + 1) for i, o in enumerate(objs) if (lab == i + 1).sum() > 1500])
    res = {}
    for (x, idx), name in zip(items, names):
        m = ndi.binary_dilation(lab == idx, iterations=3)
        a = arr.copy(); a[..., 3] = np.where(m, a[..., 3], 0)
        res[name] = save(a, f'{out}/{name}.png')
    print(json.dumps(res))

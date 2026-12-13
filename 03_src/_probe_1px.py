"""
把「列板底边带出 1px 假字块」这件事画出来。
只读第54关原图，输出标注图，不改原图。
"""
import json
import os

import cv2
import numpy as np

from char_bands import INSET, ink_mask, runs
from layout import imread_unicode

STEM = "MuMu-20261204-012608-784"
OUT = r"D:\shuzhi\out\visualizations"
IDX = 2      # C02
S = 8        # 放大倍数

meta = json.load(open(os.path.join(OUT, STEM, "roi.json"), encoding="utf-8"))
img = imread_unicode(meta["source"])
p = meta["col_plates"][IDX]

x0, y0 = p["x"], p["y"]
x1, y1 = p["x"] + p["w"] - 1, p["y"] + p["h"] - 1

# 与 char_bands 完全一致的裁剪（内缩 INSET，沿 y 切字）
cx0, cy0 = x0 + INSET, y0 + INSET
cx1, cy1 = x1 - INSET, y1 - INSET
roi = img[cy0:cy1 + 1, cx0:cx1 + 1]
m = ink_mask(roi)
prof = m.sum(axis=1)
bands = runs(prof > 0)

# 左栏：原图放大
TOP, BOT = 400, 522
crop = img[TOP:BOT, x0 - 6:x1 + 7]
big = cv2.resize(crop, None, fx=S, fy=S, interpolation=cv2.INTER_NEAREST)


def Y(y):
    return (y - TOP) * S


for s, e in bands:
    ya, yb = cy0 + s, cy0 + e
    col = (60, 200, 60) if (e - s + 1) >= 6 else (0, 0, 255)
    cv2.rectangle(big, (2, Y(ya)), (big.shape[1] - 3, Y(yb + 1)), col, 2)
    cv2.putText(big, (f"{e-s+1}px" if e-s+1 >= 6 else "1px ?"), (big.shape[1] - 92, Y(ya) + 22),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, col, 2, cv2.LINE_AA)

# 高亮那条 1px
fake = [b for b in bands if b[1] - b[0] + 1 < 6]
for s, e in fake:
    cv2.line(big, (0, Y(cy0 + s) + 3), (big.shape[1] - 1, Y(cy0 + s) + 3), (0, 0, 255), 2)

# 右栏：逐行墨水像素数条形图
W2, PADX = 300, 40
panel = np.full((big.shape[0], W2, 3), 255, np.uint8)
k = (W2 - PADX - 20) / max(1, int(prof.max()))
for i, v in enumerate(prof):
    y = Y(cy0 + i)
    if v == 0:
        continue
    colr = (0, 0, 255) if v < 40 else (150, 150, 150)
    cv2.line(panel, (PADX, y + 3), (PADX + int(v * k), y + 3), colr, S - 2)
cv2.line(panel, (PADX, 0), (PADX, panel.shape[0] - 1), (0, 0, 0), 1)
cv2.putText(panel, "ink px / row", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 1, cv2.LINE_AA)
for s, e in fake:
    cv2.putText(panel, "<- 1px, NOT a digit", (PADX + 6, Y(cy0 + s) - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2, cv2.LINE_AA)

out = os.path.join(OUT, "_probe_1px_fake_band.png")
cv2.imwrite(out, np.hstack([big, panel]))
print(out, big.shape, "bands:", [(cy0 + s, cy0 + e, e - s + 1) for s, e in bands], "prof.max:", int(prof.max()))



"""把若干块行提示板放大拼接，用于肉眼比较字距（只读原图，不改任何东西）。"""
import json
import os

import cv2
import numpy as np

from layout import imread_unicode

OUT = r"D:\shuzhi\out\visualizations"
CASES = [
    ("MuMu-20261204-012608-784", 9, "L54 R09 = 17"),
    ("MuMu-20261204-012608-784", 10, "L54 R10 = 15"),
    ("MuMu-20261204-012608-784", 11, "L54 R11 = 211"),
    ("MuMu-20261205-151436-982", 2, "L07 R02 = 38"),
    ("MuMu-20261205-151436-982", 14, "L07 R14 = 11"),
    ("MuMu-20261211-035706-099", 9, "L16 R09 = 101"),
    ("MuMu-20261211-035706-099", 14, "L16 R14 = 11"),
    ("MuMu-20261211-035706-099", 10, "L16 R10 = 17"),
]
SCALE = 5
PAD = 14

rows = []
for stem, idx, label in CASES:
    meta = json.load(open(os.path.join(OUT, stem, "roi.json"), encoding="utf-8"))
    img = imread_unicode(meta["source"])
    p = meta["row_plates"][idx]
    crop = img[p["y"]:p["y"] + p["h"], 0:p["x"] + p["w"] + 6]
    big = cv2.resize(crop, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_NEAREST)
    canvas = np.full((big.shape[0] + 2 * PAD, max(big.shape[1], 520), 3), 255, np.uint8)
    canvas[PAD:PAD + big.shape[0], 0:big.shape[1]] = big
    cv2.putText(canvas, label, (big.shape[1] + 8, PAD + 34), cv2.FONT_HERSHEY_SIMPLEX,
                0.75, (0, 0, 200), 2, cv2.LINE_AA)
    # 每 10px（原图像素）画一条淡灰竖线，便于数间距
    for x in range(0, big.shape[1], 10 * SCALE):
        cv2.line(canvas, (x, 0), (x, canvas.shape[0] - 1), (220, 220, 220), 1)
    rows.append(canvas)

wmax = max(r.shape[1] for r in rows)
rows = [cv2.copyMakeBorder(r, 0, 0, 0, wmax - r.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255)) for r in rows]
out = os.path.join(OUT, "_probe_gap_compare.png")
cv2.imwrite(out, np.vstack(rows))
print(out)

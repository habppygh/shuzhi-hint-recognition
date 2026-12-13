"""
A/B 对比两种笔画掩膜定义，检查「单字被 1px 空洞切成两半」的问题。

定义A（当前）：亮黄填充 或 近黑描边
定义B（备选）：与底板色的距离 > 阈值（即"非底板即笔画"）

判据：切出的字块里，宽度 < 6px 的碎块数量（正常单字最窄 10px，碎块就是误切）
"""
import json
import os

import cv2
import numpy as np

from layout import PLATE_BGR, PLATE_TOL, imread_unicode

OUT = r"D:\shuzhi\out\visualizations"
STEMS = [
    "MuMu-20261211-035706-099",
    "MuMu-20261211-230729-516",
    "MuMu-20261211-231556-517",
    "MuMu-20261204-012608-784",
]


def ink_a(roi):
    b, g, r = roi[:, :, 0].astype(np.int16), roi[:, :, 1].astype(np.int16), roi[:, :, 2].astype(np.int16)
    return (((b <= 160) & (g >= 200) & (r >= 200)) | ((b <= 90) & (g <= 90) & (r <= 90))).astype(np.uint8)


def ink_b(roi):
    return (np.abs(roi.astype(np.int16) - PLATE_BGR).max(axis=2) > PLATE_TOL).astype(np.uint8)


def runs(prof):
    out, s = [], None
    for i, v in enumerate(prof):
        if v and s is None:
            s = i
        elif not v and s is not None:
            out.append((s, i - 1)); s = None
    if s is not None:
        out.append((s, len(prof) - 1))
    return out


def count(plates, img, axis, fn, inset=2):
    total, frags, maxmerge = 0, 0, 0
    for p in plates:
        x0, y0 = p["x"] + inset, p["y"] + inset
        roi = img[y0:p["y"] + p["h"] - inset, x0:p["x"] + p["w"] - inset]
        m = fn(roi)
        bands = runs(m.any(axis=0) if axis == "x" else m.any(axis=1))
        total += len(bands)
        frags += sum(1 for s, e in bands if e - s + 1 < 6)
        maxmerge = max(maxmerge, max((e - s + 1 for s, e in bands), default=0))
    return total, frags, maxmerge


for stem in STEMS:
    d = os.path.join(OUT, stem)
    if not os.path.exists(os.path.join(d, "roi.json")):
        print(stem, "缺 roi.json，跳过")
        continue
    meta = json.load(open(os.path.join(d, "roi.json"), encoding="utf-8"))
    img = imread_unicode(meta["source"])
    print(f"\n### {stem}")
    for name, fn in (("A 黄/黑", ink_a), ("B 非底板", ink_b)):
        r = count(meta["row_plates"], img, "x", fn)
        c = count(meta["col_plates"], img, "y", fn)
        print(f"  {name:8s} 行: 字块={r[0]:3d} 碎块={r[1]:2d} 最宽块={r[2]:3d} | 列: 字块={c[0]:3d} 碎块={c[1]:2d} 最宽块={c[2]:3d}")

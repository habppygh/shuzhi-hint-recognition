# 阶段交接单（M2 结束 → M3 之前）

日期：2026-12-13
交接对象：下一个接手本项目的会话 / 未来的自己

---

## 1. 一句话现状

ROI 定位、棋盘锚定布局、字符块切分、笔画前景提取四层全部完成，5 张真实截图全通过。
**数字"抠出来"这件事已经稳了；"认出来"还没开始。**

## 2. 现在能做什么 / 不能做什么

| 能力 | 状态 | 入口 |
| --- | --- | --- |
| 给定一张新截图，定位 2 个提示块 + 棋盘 | 可用 | `python src/layout.py <图片路径>` |
| 板内内容框测量 | 可用 | `python src/roi.py <图片路径> ...` |
| 从底板里抠出数字笔画（含清残渣） | 可用 | `python src/char_bands.py <stem>` |
| 切出字符块 + 测 advance | 可用 | 同上，看 `char_bands.json` |
| 把字块认成 0~9 | **没做**（M3） | — |
| 把 `10` 粘连块拆开 | **没做**（M3） | — |
| 判断"双位数 / 两条独立提示" | 判据已量化，代码没写（M3） | TD-10 |
| 数织规则校验 | **没做**（M3） | — |
| AutoJs6 移植 | **没做**（最后阶段） | — |

## 3. 定死的参数（改之前先读对应 TD）

| 参数 | 值 | 文件 | 依据 |
| --- | --- | --- | --- |
| 底板色 | `BGR(90,174,206)` | `layout.py` | TD-02 |
| 空格色 | `BGR(222,239,238)` | `layout.py` | TD-15 |
| 笔画阈值 | **12** | `inkmask.INK_THRESHOLD` | TD-20（孔洞平台 10~15） |
| 板内缩 | **2px** | `inkmask.INSET` | TD-21（3px 会切真笔画） |
| 细条判据 | 长轴 ≥50% 且 短轴 ≤3px | `inkmask.STRIPE_*` | TD-21 |
| 碎屑判据 | 贴 ROI 外圈 且 面积 <40px | `inkmask.DEBRIS_MAX_AREA` | TD-21 |
| 双位数判据 | advance ≤16 | `TD-10` | 13 vs 21~25 |
| 四条相对偏移 | 2 / 3 / 5 / 5，容差 ±4 | `layout.OFF_*` / `TOL_POS` | TD-12 |

## 4. 复跑命令（都在 `D:\shuzhi\src` 下执行）

```powershell
# 布局（棋盘锚定）
python layout.py "D:\shuzhi\MuMu-20261211-035706-099.png"

# 内容框
python roi.py "D:\shuzhi\MuMu-20261211-035706-099.png"

# 切字（stem = 文件名去扩展名）
python char_bands.py MuMu-20261211-035706-099

# M2 全套调试图（写 debug/m2/<stem>/）
python m2_foreground.py all

# 多阈值指标扫描
python m2_foreground.py metrics --ts 8,10,12,15,18,20,25,30

# 对 t=20 旧基线做回归比对
python m2_regression.py
```

## 5. 环境坑（踩过的，别再踩）

1. `cv2.imread` 在含中文的 Windows 路径（如 `MuMu共享文件夹`）下**静默返回 None**。
   必须 `np.fromfile` + `cv2.imdecode`，已封装为 `layout.imread_unicode`。
2. `cv2.putText` 不支持中文，会渲染成 `???`。调试图标签一律 ASCII。
3. 两份 `## 2`、两个 `TD-05`、两个 `KI-10` 这类重复编号已在本轮清理完毕；新增条目请接着编号。

## 6. 五张样本与它们的脾气

| 样本 | 关卡 | 棋盘锚定路径 | 数字颜色 | 特点 |
| --- | --- | --- | --- | --- |
| S16 `MuMu-20261211-035706-099` | 16 | cell-color | 亮黄 58% | 主开发样本，有 30 组人工标注 |
| S17 `MuMu-20261211-230729-516` | 17 | cell-color | 亮黄 58% | 行提示最长 4 位（块宽 86） |
| S18 `MuMu-20261211-231556-517` | 18 | cell-color | 亮黄 58% | 列提示最多 4 行（块高 130） |
| S07 `MuMu-20261205-151436-982` | 7 | derived-from-plates | **暗琥珀，亮黄仅 22%** | 棋盘几乎填满；含独立 `1 1`；含真实 `9` |
| S54 `MuMu-20261204-012608-784` | 54 | derived-from-plates | **更暗，亮黄仅 8%** | 含真实 `15`（粘连 27px）与 `17`/`211` |

**S07 / S54 的数字比前三关暗一个档**，这是早期双阈值失效的根本原因，也是阈值必须压到 12 的物理依据。
它们的字形**不得进模板库**（已填格截图），棋盘填格状态**不得进算法**（TD-18）。

## 7. M3 开工前需要准备的东西

1. **`10` 的二次拆分方案**（TD-11）：第16关 R09 的 `1` 与 `0` 在 `x≈68` 相连成 29px 一块。
   需要决定是"按最小笔画列切"还是"按已知字宽组合求解"，并允许失败时输出"不确定"。
2. **模板来源纪律**：S16/17/18 的字形可用；S07/S54 不可用。`9` 目前只有 S07 里有。
3. **评估口径**：唯一 ground truth 是 `SAMPLE_INVENTORY.md` §3（第16关 30 组）。三层分开报（字符/clue/组）。
4. **仍缺的样本**：`12/13/14` 双位数、单行/单列 6 条以上提示的关卡、数字颜色更暗的关卡。

## 8. 本轮改动清单

- 新增 `src/inkmask.py`、`src/m2_foreground.py`、`src/m2_regression.py`
- 修改 `src/char_bands.py`（改用 `inkmask.clean_mask`，接口不变）
- 新增 `debug/m2/<stem>/`（5 套 × 10 文件 + 30 张单品图）、`debug/m2/metrics_all.json`
- 新增 `out/baseline_t20/<stem>.json`（t=20 旧切字基线，回归对照）
- 新增 `reports/M2_FOREGROUND_ANALYSIS.md`、`reports/HANDOFF.md`
- 归位 `reports/REPORT_阶段一_20261213.md`（原在项目根）
- 更新 `PROJECT_STATUS.md`、`TECHNICAL_DECISIONS.md`（TD-12 更名、TD-16 标注作废、新增 TD-20/21、TD-05 去重）、
  `KNOWN_ISSUES.md`（KI-01/02/03/06 重写、KI-10 重复编号改为 KI-14 并关闭、新增 KI-15）、
  `SAMPLE_INVENTORY.md`（合并重复 §2、补覆盖矩阵、新增 §6 评估协议）
- 未触碰任何原始截图

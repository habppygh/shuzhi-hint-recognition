# 阶段交接单（M3-A 结束 → M3-B 之前）

日期：2026-12-13
交接对象：下一个接手本项目的会话 / 未来的自己

---

## 1. 一句话现状

ROI 定位、棋盘锚定布局、字符块切分、笔画前景提取、**字符实例与模板库**五层完成，5 张真实截图全通过。
**字已经"抠干净、切整齐、编好号、存成模板"了；"认出来"还没开始。**

## 2. 现在能做什么 / 不能做什么

| 能力 | 状态 | 入口 |
| --- | --- | --- |
| 给定一张新截图，定位 2 个提示块 + 棋盘 | 可用 | `python src/layout.py <图片路径>` |
| 板内内容框测量 | 可用 | `python src/roi.py <图片路径> ...` |
| 从底板里抠出数字笔画（含清残渣） | 可用 | `python src/char_bands.py <stem>` |
| 切出字符块 + 测 advance | 可用 | 同上，看 `char_bands.json` |
| 把字块映射成"字符实例"（含标注） | 可用 | `m3_common.instances()` |
| 字符真实宽高测量 | 可用 | `m3_common.char_boxes()`（不要用 `cross0/cross1`，见 KI-17） |
| `10` 粘连块拆分 | 可用（三证交叉） | `python src/m3_split.py` |
| 真实字符模板库 | 可用（94 份） | `templates/digits/` + `python src/m3_templates.py` |
| 把字块认成 0~9 | **没做**（M3-B） | — |
| 判断"双位数 / 两条独立提示" | 判据已量化，代码没写（M4） | TD-10 |
| 数织规则校验 | **没做**（M4） | — |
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
| 字符归一化 | 高度 24 + 外接框居中，画布 32×32 | `m3_templates.normalize` | TD-24 |
| 形状失真上限 | ≤ 0.15（log2） | `m3_templates.compare_schemes` | TD-24 |
| `10` 拆分切点 | cut=10（左 11px / 右 18px） | `m3_split` 结果 | TD-23 |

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

# M3-A：字符覆盖审计（生成 coverage.json + 两张图）
python m3_audit.py

# M3-A：10 粘连块三方案拆分实验
python m3_split.py

# M3-A：归一化比较 + 重建模板库（会先清空 templates/digits）
python m3_templates.py
```

依赖顺序：`m3_templates.py` 需要先跑过 `m3_split.py`（读 `debug/m3/split_10_report.json` 拿切点）。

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

## 7. M3-B 开工前需要准备的东西

1. **分类器必须允许 UNKNOWN**：`9` 零样本、`0` 只有 1 份 derived、`6/7/8` 各 1 份。
   不许"取最像的类"硬顶，`0` 与 `9` 要走 UNKNOWN。
2. **模板来源纪律**：只用 `templates/digits/` 里 `S16_independent` 的 93 份；
   `0` 那一份标 `derived_from_glued_block`，单独对待；S07/S54 永不入库。
3. **评估口径**：唯一 ground truth 是 `SAMPLE_INVENTORY.md` §3（第16关 30 组）。三层分开报（字符/clue/组）。
4. **跨关验证顺序**：先用 S16 建模板并在 S16 上自测（必然会好，只作冒烟测试），
   再用 S17/S18 验证泛化；**不允许拿 S17/S18 调参后宣称准确率**。
5. **仍缺的样本**：`9`（最高优先）、`0`/`6`/`7`/`8` 的更多样本、数字更暗的关卡、提示条数 6~8 的关卡。

## 8. M3-A 改动清单

- 新增 `src/m3_common.py`（标注表、字符实例枚举、bbox 实测）、`src/m3_audit.py`、`src/m3_split.py`、`src/m3_templates.py`
- 新增 `templates/digits/0~9/`（94 份样本 × 4 文件 + `index.json`，0.15 MB）
- 新增 `debug/m3/`：`coverage.json`、`coverage_counts.png`、`coverage_grid.png`、
  `split_10_report.json`、`split_10_profile.png`、`split_10_compare.png`、
  `norm_compare.json`、`norm_compare.png`、`templates_orig_vs_norm.png`
- 新增 `reports/M3A_CHAR_TEMPLATES.md`
- 更新 `PROJECT_STATUS.md`、`TECHNICAL_DECISIONS.md`（新增 TD-22~25）、
  `KNOWN_ISSUES.md`（KI-07 更新、KI-15 补 36 个贴边样本、新增 KI-16/KI-17）、
  `SAMPLE_INVENTORY.md`（新增 §7 字符级覆盖与模板库）
- **未改动** `inkmask.py` / `char_bands.py` / `layout.py` / `roi.py`（M2 已验证参数全部原样）
- 未触碰任何原始截图

## 9. M3-A.1 交接（2026-12-13）

**状态**：M3-A 经外部审核为"有条件通过"，M3-A.1 已完成 8 项修正，**等人工复审后才进 M3-B**。

必读顺序：`reports/M3A1_AUDIT.md` → `TECHNICAL_DECISIONS.md` TD-26~31 → `KNOWN_ISSUES.md` KI-18~21。

### 9.1 修了什么

| 文件 | 改动 |
| --- | --- |
| `src/m3_templates.py` | `_split_gate()` 五道闸门；`compare_schemes()` 主/扩展比较分离；`write_library()` 重建前备份；`normalize()` 加可选 `interp/thr`（默认不变）；derived `0` 坐标公式修正 |
| `src/m3_split.py` | 报告新增 `block.stem` / `block.source_sha256`（算法未动） |
| `src/m3a1_audit.py`（新） | 拓扑 / 重采样稳定性 / N1b 诊断 / 重复性 / derived 0 溯源 |
| `src/m3a1_selftest.py`（新） | 闸门 9 个负向用例 + 坐标与备份自检 |
| `src/m3b_split_plan.py`（新） | 按板分组划分方案（只统计） |

未动：`inkmask.py`、`char_bands.py`、`layout.py`、`roi.py`、`m3_common.py`、`m3_audit.py`。

### 9.2 三个必须在 M3-B 前知道的事实

1. **有效变体只有 23 个**（94 份样本、63 份唯一位图、IoU≥0.95 聚成 23 类）。`1` 的 43 份只有 3 个变体。
   所以"样本充足"是假象，分组交叉验证能证明的上限就是"23 个变体可分"。
2. **`5` 只有 4 样本 4 板**，k=5 分组只剩 4 折有效；`3` 有 1 折无测试样本；`6/7/8` 单例 0 折可用。
   报告必须写"样本数/有效折数"，不能只报百分比。
3. **N1 会闭掉 `4` 的一个 1~2px 孔洞**（唯一一例）。若 M3-B 用孔洞数当特征，必须换 N1b（最近邻）
   或不用该特征。N1 仍是当前基线，模板库未改。

### 9.3 M3-B 评估口径（已定稿，见 TD-29）

- 按**提示板**分组，GroupKFold k=5，同板字符必须同折。
- 三层指标同时输出：已支持类别准确率（1~5/90）、识别覆盖率（95）、端到端有效识别率（95，UNKNOWN 记未识别）。
- `0`/`9` 强制 UNKNOWN；`6/7/8` 只报诊断；UNKNOWN 不得分配给最相似类。
- S16 内部交叉验证只能称内部验证；跨关泛化必须 S17/S18 盲测。

### 9.4 复跑

```
python src/m3_split.py        # 产出带 source_sha256 的报告（m3_templates 依赖）
python src/m3_templates.py    # 重建模板库（自动备份）+ 归一化比较
python src/m3a1_audit.py      # 拓扑/重复性/溯源检查
python src/m3a1_selftest.py   # 闸门负向用例，必须全过
python src/m3b_split_plan.py  # 划分方案
```

---

## 10. M3-A.2 交接（2026-12-13）

M3-B 开工前最后一次小修正，只修分组与聚类口径，**没有开发分类器、没改 N1、没改 M2、没重做模板、没加截图**。

### 10.1 改了哪些文件

| 文件 | 改动 |
| --- | --- |
| `src/m3b_split_plan.py` | `folds()` 由 `fs[j % k]` 轮询改为真 `sklearn GroupKFold(5)`；输出加 `generator` / `sklearn_version` |
| `src/m3a2_groupkfold.py`（新） | 划分 + 6 条断言 + 折表，产出 `m3a2_groupkfold.json` / `m3a2_tables.md` |
| `src/m3a2_cluster_audit.py`（新） | 单链接（复用 `m3a1_audit._cluster_iou` 原函数）+ 完全链接 + 三阈值，产出 `m3a2_cluster_audit.json` |
| `src/m3a2_verify.py`（新） | 19 项自查，全量重算，失败返回非 0 |
| `debug/m3/m3b_split_plan.json` | 重生成（真 GroupKFold） |
| `debug/m3/m3b_split_plan_roundrobin_superseded.json`（新） | 旧轮询结果归档，不删 |

未动：`inkmask.py`、`char_bands.py`、`layout.py`、`roi.py`、`m2_*.py`、`m3_common.py`、`m3_audit.py`、
`m3_split.py`、`m3_templates.py`、`m3a1_audit.py`、`m3a1_selftest.py`、94 份模板与 `index.json`。

### 10.2 三个必须知道的事实（覆盖 9.2 的对应条目）

1. **`GroupKFold` 现在是真的**（sklearn 1.10.0）。旧报告里 `5` 的"4/5 折有效"是轮询结果，**错的**；
   真实 GroupKFold 下 `5` 只有 **2/5**（`0,0,1,3,0`）。`3` 4/5（fold2 无测试），`1/2/4` 5/5。
   权威划分只有一份：`debug/m3/m3a2_groupkfold.json`（含 93 条 `sample_to_fold`）。
2. **变体数要报两个口径**：单链接 23 / 完全链接 29（0.95）。`1` 有 36 样本簇、簇内最小两两 IoU 0.9118；
   `2` 有 8 样本簇、最小 0.8680。四个数（94 原始 / 63 唯一位图 / 23 单链接 / 29 完全链接）分开写，
   都**不是**"独立真实样本数量"。
3. **N1 定案了**：保持基线，不换 N1b，模板库不动，孔洞数不作硬性条件。
   M3-B 需做三组同划分对照：A（N1 形状）/ B（N1 + native 拓扑）/ C（N1b 形状）。

### 10.3 M3-B 开工前置

- 数据划分：直接用 `m3a2_groupkfold.json` 的 `sample_to_fold`，不要再自己分折。
- 三层指标不变（TD-29）；`0`/`9` 强制 UNKNOWN，`6/7/8` 只报诊断。
- `5` 的任何准确率必须标"4 样本 / 2 折"，不得与 `1~4` 并列。
- 组 A/B/C 不得混用训练集与测试集，不得用一组的调参结果去报另一组的数字。

### 10.4 复跑

```
python src/m3a2_groupkfold.py     # 划分 + 断言 + 折表
python src/m3a2_cluster_audit.py  # 双口径聚类
python src/m3b_split_plan.py      # 真 GroupKFold 重生成划分方案
python src/m3a2_verify.py         # 19 项自查，必须退出码 0
```

新依赖：`scikit-learn 1.10.0`（连带 scipy 1.18.1 / joblib 1.6.0 / threadpoolctl 3.8.0）。

---

## 11. M3-A.2.1 交接（2026-12-14）

审核判定 M3-A.2 主体通过，两项要补：验收脚本不够独立、跨板重复字形泄漏未审计。本阶段只补这两项。

### 11.1 改了哪些文件

| 文件 | 改动 |
| --- | --- |
| `src/m3a2_verify.py` | 重写：聚类自 94 份模板独立重算（numpy IoU + BFS 单链接 + 矩阵完全链接），逐簇比成员与 min/mean/max；新增 **5 个篡改负测试**；28 项自查 |
| `src/m3a2_cluster_audit.py` | 仅给每个簇补 `members`（成员 id），簇数与统计数值一字未变 |
| `src/m3a2_1_leak_audit.py`（新） | 跨板重复泄漏 + 字形变体隔离可行性 |
| `debug/m3/m3a2_1_leak.json`（新） | 泄漏审计全量 |
| `debug/m3/m3a2_cluster_audit.json` | 补 `members`（其余不变） |

未动：`m3a2_groupkfold.py`、`m3b_split_plan.py`、`m3a1_*`、`m3_*.py`、`layout/roi/inkmask/char_bands/m2_*`、
94 份模板、五折主分组。

### 11.2 三个必须知道的事实

1. **验收脚本现在能抓篡改**：5 种破坏（改簇数 / 挪成员 / 改 min / 改完全链接簇数 / 改 mean）全部检出。
   改之前只读 JSON 数字做自洽检查，前三种会漏过。
2. **33% 的测试样本带同像素副本**：31/93（`1` 29/43、`2` 2/16）。板级准确率对 `1` 系统性偏乐观，
   不能当识别能力证据。
3. **B 组方案已定**：按完全相同位图分 63 组做 GroupKFold，泄漏按构造 0，`5` 反而有 3/5 可用；
   但它只隔离逐像素相同，434 对近似字形仍会出现在训练侧，报告必须写明（KI-24）。

### 11.3 M3-B 开工前置

- A/B 双评估（TD-35），分开报，不得合成一个数。
- A 用 `m3a2_groupkfold.json`；B 用 `m3a2_1_leak.json` 里 `V1_exact_bitmap_groupkfold` 的分组思路（63 组 / k=5）。
  **（M3-A.2.2 更正：B 组改为 `m3a2_2_variant_groupkfold.json`，93 份 / 62 组，详见 §12）**
- 其余不变：`0`/`9` UNKNOWN、`6/7/8` 诊断、`5` 标"4 样本 / 2 折"（B 组 3/5）、S17/S18 盲测。

### 11.4 复跑

```
python src/m3a2_cluster_audit.py    # 聚类（含成员）
python src/m3a2_verify.py           # 28 项，必须退出码 0（含 5 个篡改负测试）
python src/m3a2_1_leak_audit.py     # 跨板泄漏 + 变体隔离可行性
```

## 12. M3-A.2.2 交接（2026-12-14）

审核方发现 V1（字形变体隔离）的数据范围有误：A 组筛了 93 份，V1 却对全部 94 份（含 derived `0`）分组，
旧 V1 fold4 因此出现 `0:1`。本阶段只修这一处，不重做 M3-A.2.1。

### 12.1 改了哪些文件

| 文件 | 改动 |
| --- | --- |
| `src/m3a2_2_variant_split.py`（新） | V1 重建：仅 93 份 `S16_independent`、位图为组、`GroupKFold(5)`、组数现场重算、11 项断言 |
| `src/m3a2_1_leak_audit.py` | 只改 V1 段：输入从 `items`(94) 改为 `indep_ids`(93)，其余统计逻辑未动 |
| `debug/m3/m3a2_2_variant_groupkfold.json`（新） | V1 权威划分：62 组、93 条 `sample_to_fold`、每折样本/板/数字、11 项断言、旧版对照 |
| `debug/m3/m3a2_1_leak.json` | 重跑后 V1 段更新（62 组）；其余段与归档版逐项一致 |
| `debug/m3/m3a2_1_leak_v1_all94_superseded.json`（新） | 旧 V1（94 份口径）归档 |
| `reports/M3A2_2_AUDIT.md`（新） | 本阶段报告 |
| `reports/M3A2_1_AUDIT.md` | 末尾追加"更正（M3-A.2.2）"说明，正文未改 |

未动：A 组板级划分（`m3a2_groupkfold.json`）、94 份模板、N1、M2、前景参数、聚类 JSON、V3 分量分析。

### 12.2 三个必须知道的事实

1. **组数是 62，不是 63**。derived `0` 的位图整组被排除。所有旧材料里的"63 组"作废。
2. **V1 折号与 A 组折号毫无对应关系**。组集合变了，GroupKFold 整体重排，新旧 V1 之间也不能按号对比；
   A/B 各有各的折图，禁止对齐。
3. **V1 丢掉了板级隔离**：fold2、fold3 的测试样本 100% 有同板选手在训练集（其余折 53%~67%）。
   V1 只回答"同像素副本不在训练集时能否识别"，不能替代 A 组的主评估（KI-25）。

### 12.3 M3-B 开工前置

- A 用 `m3a2_groupkfold.json`（板级，93 份，`5`=2/5）。
- B 用 `m3a2_2_variant_groupkfold.json`（位图级，62 组，93 份，泄漏 0，`3`=5/5、`4`=4/5、`5`=3/5）。
- 分开报，禁止合成一个准确率；也禁止把 B 称作"全新字形"（近似对还有 434 份）。
- 其余纪律不变：`0`/`9` 强制 UNKNOWN、`6/7/8` 只报诊断、S17/S18 保持盲测、相同位图不算独立变体证据。

### 12.4 复跑

```
python src/m3a2_2_variant_split.py  # 必须输出"断言 11 项：PASS 11 / FAIL 0"，退出码 0
python src/m3a2_1_leak_audit.py     # 泄漏 31/93 不变；V1 段现为 93 份口径
```

`m3a2_2` 依赖 `m3a2_groupkfold.json`（B1 断言）与 `m3a2_1_leak_v1_all94_superseded.json`（B10 对照），
缺任一份会直接报错退出，不会静默跳过。

## 13. M3-B.1 交接（2026-12-14）

进入分类阶段的第一轮：只做 N1 + 1-NN 的可解释基线，不改任何冻结模块。

### 13.1 改了哪些文件

| 文件 | 说明 |
| --- | --- |
| `src/m3b1_classifier.py`（新） | 1-NN（Hamming / IoU / 欧氏）× A/B 两套划分；17 项断言 + 6 项负测试；输出全量预测与可视化 |
| `src/m3b1_metrics.py`（新） | 混淆矩阵 / 每类 P-R-F1 / 宏平均与加权平均 / 分位数 |
| `debug/m3/m3b1_results.json`（新） | 558 条逐样本预测、每折训练/测试 ID、距离与 margin 分布、阈值、断言与负测试记录 |
| `debug/m3/m3b1_errors.png`（新） | 10 例：3 个诊断 6/7/8 + 7 个最小间隔正式样本（RAW / N1 / 最近邻 三格） |
| `reports/M3B1_BASELINE.md`（新） | 本轮报告 |

未动：`inkmask/char_bands/layout/roi`、M2、N1、94 份模板、A 组与 B 组划分 JSON。

### 13.2 三个必须知道的事实

1. **6 种组合全部 1.0000，但这没有判别力**。B 组同数字最近邻距离中位数 0.0096（IoU），正式类间最近 0.2209，
   类内比类间小 20 倍；A 组 34.4% 测试样本有逐像素副本。结论只能写到"链路可用"（KI-27）。
2. **Hamming 与欧氏是同一个度量**（\(L_2=\sqrt{\mathrm{Hamming}\times N}\)，最近邻 93/93 相同）。
   真正独立的是 IoU，且 IoU 裕度最大 → M3-B.2 起以 IoU 为主、Hamming 对照，不要再加欧氏（TD-37）。
3. **B 组的隔离在样本空间，不在特征空间**：`C03_2` 与 `C04_2` 位图不同、N1 后逐像素相同 → 2 例零距离（KI-26）。
   B 组只能说"原始位图不跨边界"。

### 13.3 M3-B.2 开工前置

- 先做 **S17/S18 冻结参数盲测**，拿到第一份有错误的混淆矩阵；在此之前不做任何调参（否则盲测身份作废）。
- 拒识改相对量 \(d_2/d_1\) 或 \((d_2-d_1)/d_2\)，只在有错误的评估集上校准（KI-28 / TD-38）。
- 诊断 6/7/8 已给出方向：`6→5`（只差一个孔洞）、`8→3`、`7→2`（换度量变 3）→ M3-B.3 的 native 拓扑特征应优先做孔洞与连通域。
- 纪律不变：A/B 各用各的折图、分开报、不合成；`5` 标"4 样本 / A 2 折 / B 3 折"；`0/9` 强制 UNKNOWN。

### 13.4 复跑

```
python src/m3b1_classifier.py    # 17 项断言 + 6 项负测试，必须退出码 0
```

依赖 `m3a2_groupkfold.json`、`m3a2_2_variant_groupkfold.json`、`templates/digits/`（只读）；缺一则报错退出。

## 14. M3-B.2 前置交接：S17/S18 盲测可执行性审计（2026-12-14）

一句话：**数据能跑，标签没有，重复度太高。** 结论是"有条件通过"，正式盲测等标签。

### 14.1 新增 / 改动

| 文件 | 说明 |
| --- | --- |
| `src/m3b2_blind_audit.py`（新） | 只读审计：登记两关 + 查标签存在性 + 量化与 S16 池重复度 + 冻结完整性；18 项断言 + 3 个负测试 |
| `debug/m3/m3b2_blind_audit.json`（新） | 全量审计结果（不含任何类别字段，也不含命中样本 ID） |
| `reports/M3B2_AUDIT.md`（新） | 审计报告（含标签封存协议与 M3-B.2 执行清单） |
| 文档 | PROJECT_STATUS（阶段行 / 审计摘要 / 下一步）、TD-39、TD-40、KI-29、KI-30、本文件 §14 |

未动：所有冻结模块（11 个文件与 `v3.4.0-m3b1` 逐字节一致，断言已过）、模板库（0 个 S17/S18 字形）。

### 14.2 三个数字要记住

1. **字块数 94（S17）/ 84（S18）**，30 块板齐全，无空块、无粘连块、无超宽块；宽高范围与 S16 完全一致（11~19 / 24~26）。
2. **重复度**：S17 有 59/94（62.8%）、S18 有 59/84（70.2%）与训练池 N1-IoU ≥0.95；S18 有 29 个逐像素完全相同。
3. **IoU<0.90 的只有 15 个**（7 + 8）——这 15 个是这次盲测唯一可能"有信息量"的部分。

### 14.3 现在的阻塞点

**没有 S17/S18 标签，一个都没有。** 仓库里 7 个文本提到这两关（含交接单与本报告），结构化标签 0 个；人工标注表只有 S16。
所以下一步不是写代码，是等人给标签（60 组：每关 15 行 + 15 列；行左→右，列下→上）。

### 14.4 下一轮怎么跑（标签到位后）

1. 独立标注者产出 `labels_<stem>.json`，只交 SHA256，文件不进仓库/不进 zip/不进聊天（TD-39）；
2. 新脚本 `src/m3b2_blind_test.py`：S16 的 93 份 formal 做训练池 → 对两关 94/84 个字块取 1-NN（IoU 主、Hamming 对照）；
3. 预测 JSON 出来后先公布 SHA256，再解封比对（TD-39 第③④步）；
4. 报告第一段写"预期≈1.0 及原因（62.8% / 70.2% 重复）"，再写结果；错误样本原样记录，不许回头调参；
5. 断言至少要覆盖：字块数与审计一致、训练池只有 1~5、模板未改、`0/9` 强制 UNKNOWN、`6/7/8` 只诊断、预测哈希一致。

### 14.5 复跑

```
cd D:\shuzhi\src
python m3b2_blind_audit.py     # 18 项断言 + 3 项负测试，必须退出码 0
```


## 15. 状态交接：标签封存阶段（2026-12-14）

审核结论：**M3-B.2 前置审计通过；正式盲测继续冻结，不返工、不提前开发。**

### 15.1 本轮只加了协议，没有加代码

| 文件 | 说明 |
| --- | --- |
| `reports/M3B2_PROTOCOL.md`（新） | 六环节证据表、字节级哈希规则、预测封存三元组、准入清单（9 条）、命令模板、附录 A 空表 |
| 文档 | TD-41（封存证据链）、PROJECT_STATUS（阶段行 / 下一步 / 关键文件）、本文件 §15 |

**没有写 `src/m3b2_blind_test.py`**，也没有为 15 个低 IoU 字块动任何参数。

### 15.2 三条新规则（比 TD-39 更硬）

1. **哈希对原始字节**：同时记 SHA256 与字节数；禁止 `ConvertFrom-Json | ConvertTo-Json` 回存、禁止美化排版、
   禁止改缩进、禁止换行符转换、禁止 BOM/无 BOM 混用。内容一样不算数，字节一样才算数。
2. **预测封存三元组**：`git rev-parse HEAD`（工作树 clean）+ 两关 roi/char_bands/原图哈希 + 模板库清单哈希
   + 环境版本与种子。只封预测文件哈希不能证明"用的是冻结规则"。
3. **顺序可证**：预测哈希的公布时间必须早于标签解封；预测文件不包含自身哈希（自指悖论），
   自身哈希写进封存记录与提交信息。

### 15.3 现在的状态

- 准入 1~4 已满足（ROI、结构、冻结一致性、标签未进仓库/发布包）；
- 准入 5~9 全部卡在两份标签的 SHA256；
- 拿到 SHA256（+字节数）后才写 `src/m3b2_blind_test.py`，跑完先公布预测哈希，再解封评分。

### 15.4 下一轮报告必须写什么

先写预期（S17 62.8% / S18 70.2% 字块与训练池 IoU≥0.95，S18 有 29 个逐像素相同 → 预期≈1.0，原因是重复渲染），
再回答三个问题：预测对了多少（两关分开）／错在哪类数字与哪种图像特征／多少来自真正不同字形、多少只是容易样本。
不许把两关合成一个准确率，不许用准确率回避独立性不足（KI-29）。

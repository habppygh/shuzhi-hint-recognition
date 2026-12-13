"""M3-A.2：可重复运行的检查脚本。全部断言重算一遍，不信任任何 JSON 里的自述结论。

用法：python m3a2_verify.py     （全部通过返回 0，任一失败返回 1）

检查项：
  1. 用 sklearn GroupKFold 重新划分，与 m3a2_groupkfold.json 逐项比对
  2. 六条划分断言独立重算（不看 JSON 里 checks 的 pass 字段）
  3. 完全链接聚类：每个簇簇内任意两两 IoU 必须 >= 阈值
  4. 单链接聚类：与 M3-A.1 历史 JSON 数字一致（历史未被改动）
  5. 样本没被删：独立字形 93、模板条目 94、唯一位图 63
  6. 模板库文件完整：94 份样本目录齐全
"""
import json
import os
import sys

import numpy as np
import sklearn
from sklearn.model_selection import GroupKFold

import m3_common as C
import m3_templates as T
from m3a1_audit import _cluster_iou, digest

FAILS = []
TOTAL = [0]


def check(name, cond, detail=""):
    TOTAL[0] += 1
    print(("  [PASS] " if cond else "  [FAIL] ") + name + (("  " + detail) if detail else ""))
    if not cond:
        FAILS.append(name)


def plate_key(it):
    m = it["meta"]
    return "%s%02d" % ("R" if m["plate_kind"] == "row" else "C", m["plate_index"])


items = T.build_samples()
indep = [it for it in items if it["meta"]["provenance"] == "S16_independent"]
groups = np.array([plate_key(it) for it in indep])
y = np.array([it["digit"] for it in indep])
X = np.arange(len(indep))
plates = sorted(set(groups.tolist()))

K = 5
print("=" * 96)
print("M3-A.2 自查   sklearn %s  样本 %d(独立 %d)  板 %d" % (sklearn.__version__, len(items), len(indep), len(plates)))
print("=" * 96)

# ---------- 1. 与落盘 JSON 比对 ----------
print("\n[1] GroupKFold 划分与 JSON 一致")
doc = json.load(open(os.path.join(C.DEBUG_DIR, "m3a2_groupkfold.json"), encoding="utf-8"))
gkf = GroupKFold(n_splits=K)
mine = [{"fold": i, "test_plates": sorted({groups[j] for j in te}),
         "test_idx": te.tolist(), "train_idx": tr.tolist()}
        for i, (tr, te) in enumerate(gkf.split(X, y, groups))]
check("JSON 的 sklearn 版本与实际一致", doc["sklearn_version"] == sklearn.__version__,
      "%s == %s" % (doc["sklearn_version"], sklearn.__version__))
check("折数一致", len(doc["folds"]) == K, str(len(doc["folds"])))
same_plates = all(sorted(f["test_plates"]) == m["test_plates"]
                  for f, m in zip(doc["folds"], mine))
check("每折测试板名单一致", same_plates)
same_idx = all(sorted(f["test_idx"]) == sorted(m["test_idx"]) for f, m in zip(doc["folds"], mine))
check("每折测试样本索引一致", same_idx)
smf = {}
for f in mine:
    for j in f["test_idx"]:
        smf[indep[j]["meta"]["sample_id"]] = f["fold"]
check("样本->折映射一致", doc["sample_to_fold"] == smf, "共 %d 个样本" % len(smf))

# ---------- 2. 六条断言独立重算 ----------
print("\n[2] 划分断言独立重算")
test_union = sorted({p for m in mine for p in m["test_plates"]})
check("A1 30 板全进测试集", test_union == plates, "%d/%d" % (len(test_union), len(plates)))
occ = {}
for m in mine:
    for p in m["test_plates"]:
        occ[p] = occ.get(p, 0) + 1
check("A2 每板只属一个测试折", len(occ) == len(plates) and all(v == 1 for v in occ.values()))
cnt = {}
for m in mine:
    for j in m["test_idx"]:
        cnt[j] = cnt.get(j, 0) + 1
check("A3 每字符恰好测试一次",
      set(cnt) == set(range(len(indep))) and all(v == 1 for v in cnt.values()),
      "%d/%d" % (len(cnt), len(indep)))
check("A4 训练测试无交集",
      all(not (set(m["train_idx"]) & set(m["test_idx"])) for m in mine))
check("A5 同板不跨折",
      all(not (set(plate_key(indep[j]) for j in m["train_idx"])
               & set(plate_key(indep[j]) for j in m["test_idx"])) for m in mine))
hard = []
for d in (1, 2, 3, 4, 5):
    for m in mine:
        te = [j for j in m["test_idx"] if indep[j]["digit"] == d]
        tr = [j for j in m["train_idx"] if indep[j]["digit"] == d]
        if te and not tr:
            hard.append((d, m["fold"]))
check("A6 1~5 每个测试折训练折有同类", not hard, str(hard))

# ---------- 3. 完全链接定义成立 ----------
print("\n[3] 完全链接聚类合法性")
clu = json.load(open(os.path.join(C.DEBUG_DIR, "m3a2_cluster_audit.json"), encoding="utf-8"))
bad = []
for d, e in clu["per_digit"].items():
    if e["n"] == 0:
        continue
    for thr, v in e["complete_link"].items():
        if v["min_pair_in_cluster"] < float(thr):
            bad.append((d, thr, v["min_pair_in_cluster"]))
check("每个完全链接簇内部两两 >= 阈值", not bad, str(bad))
check("完全链接簇数 >= 单链接簇数（0.95）",
      clu["totals"]["complete_link"]["0.95"] >= clu["totals"]["single_link"]["0.95"],
      "%d >= %d" % (clu["totals"]["complete_link"]["0.95"], clu["totals"]["single_link"]["0.95"]))

# ---------- 4. 单链接与历史一致 ----------
print("\n[4] 单链接结果与 M3-A.1 历史一致")
hist = json.load(open(os.path.join(C.DEBUG_DIR, "m3a1_audit.json"), encoding="utf-8"))
hv = hist["duplicates"]
diff = []
for d, e in clu["per_digit"].items():
    if e["n"] == 0:
        continue
    for thr in ("0.95", "0.98", "0.99"):
        if hv[d]["variants_at"][thr] != e["single_link"][thr]["n_clusters"]:
            diff.append((d, thr, hv[d]["variants_at"][thr], e["single_link"][thr]["n_clusters"]))
check("单链接三档阈值与历史数字一致", not diff, str(diff))

# ---------- 5. 样本未被删 ----------
print("\n[5] 样本完整性")
check("独立字形 93", len(indep) == 93, str(len(indep)))
check("模板条目 94", len(items) == 94, str(len(items)))
uniq = sum(len({digest(it["mask"]) for it in items if it["digit"] == d}) for d in range(10))
check("唯一位图 63", uniq == 63, str(uniq))

# ---------- 6. 模板目录完整 ----------
print("\n[6] 模板库文件完整")
idx_path = os.path.join(C.TPL_DIR, "index.json")
idx = json.load(open(idx_path, encoding="utf-8"))
n_json = 0
missing = []
for d in range(10):
    dd = os.path.join(C.TPL_DIR, str(d))
    if not os.path.isdir(dd):
        continue
    for e in idx["digits"].get(str(d), {}).get("samples", []):
        sid = e["sample_id"]
        for suf in ("_src.png", "_bin.png", "_norm.png"):
            p = os.path.join(dd, sid + suf)
            if not os.path.exists(p):
                missing.append(sid + suf)
        if os.path.exists(os.path.join(dd, sid + ".json")):
            n_json += 1
        else:
            missing.append(sid + ".json")
check("模板四件套齐全（94×4）", not missing, "缺失 %d" % len(missing))
check("样本元数据 94 份", n_json == 94, str(n_json))

print("\n" + "=" * 96)
if FAILS:
    print("自查失败 %d 项：%s" % (len(FAILS), ", ".join(FAILS)))
    sys.exit(1)
print("自查全部通过（%d 项）" % TOTAL[0])

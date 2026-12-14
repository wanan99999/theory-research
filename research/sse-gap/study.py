# 上证指数跳空高开 / 高开 / 跳空低开 / 低开之后的盘中走势 → results.json
# 数据：research/us-overnight/cache/idx2.pkl（腾讯日线 OHLC，prep2.py 生成）
import os, json, pickle
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
d = pickle.load(open(os.path.join(os.path.dirname(HERE), "us-overnight", "cache", "idx2.pkl"), "rb"))["sh000001"]
d = d[d.index >= "2014-12-01"].copy()
pc, ph, pl = d.close.shift(1), d.high.shift(1), d.low.shift(1)
d["gap"] = (d.open / pc - 1) * 100
d["intra"] = (d.close / d.open - 1) * 100
d["ret"] = (d.close / pc - 1) * 100
d["hi"] = (d.high / d.open - 1) * 100
d["lo"] = (d.low / d.open - 1) * 100
d["nxt"] = d.ret.shift(-1)
t = pd.Series("平开", index=d.index)
t[d.open > ph] = "跳空高开"; t[(d.open > pc) & (d.open <= ph)] = "高开"
t[d.open < pl] = "跳空低开"; t[(d.open < pc) & (d.open >= pl)] = "低开"
d["t"] = t
d["back"] = np.where(d.gap > 0, d.low <= pc, np.where(d.gap < 0, d.high >= pc, np.nan))          # 盘中回到昨收
d["fillgap"] = np.where(t == "跳空高开", d.low <= ph, np.where(t == "跳空低开", d.high >= pl, np.nan))  # 当天回补缺口
# 跳空缺口 N 天内回补（含当天）
H, L = d.high.values, d.low.values
fillN = {}
for n in (1, 5, 20):
    v = np.full(len(d), np.nan)
    for i in range(1, len(d)):
        if i + n > len(d):
            continue
        if t.iloc[i] == "跳空高开":
            v[i] = float(L[i:i + n].min() <= ph.iloc[i])
        elif t.iloc[i] == "跳空低开":
            v[i] = float(H[i:i + n].max() >= pl.iloc[i])
    d["fill%d" % n] = v
d = d[d.index >= "2015-01-01"]
ASOF = str(d.index[-1].date())
SHOCK = (d.index >= "2024-09-24") & (d.index <= "2024-10-14")
TYPES = ["跳空高开", "高开", "低开", "跳空低开"]
REG = [("pre", "此前 2023.1~2024.9", "2023-01-01", "2024-09-23"), ("r1", "震荡期①", "2024-10-11", "2025-04-07"), ("r2", "上升期①", "2025-04-08", "2025-11-13"),
       ("r3", "震荡期②", "2025-11-14", "2026-03-23"), ("r4", "上升期②", "2026-03-24", "2026-05-13"), ("r5", "下行期", "2026-05-14", ASOF)]
GRP = {"上升期": ["r2", "r4"], "震荡期": ["r1", "r3"], "下行期": ["r5"], "此前（参考）": ["pre"]}


def pct(s):
    s = s.dropna(); return None if len(s) == 0 else round(float(s.mean() * 100), 1)


def stat(D, base=None):
    if len(D) == 0:
        return None
    o = {"n": int(len(D)), "share": None, "gap": round(D.gap.mean(), 3), "intra": round(D.intra.mean(), 3), "intra_med": round(D.intra.median(), 3),
         "intra_up": round((D.intra > 0).mean() * 100, 1), "intra_dn": round((D.intra < 0).mean() * 100, 1),
         "big_up": round((D.intra >= 0.5).mean() * 100, 1), "big_dn": round((D.intra <= -0.5).mean() * 100, 1),
         "q25": round(D.intra.quantile(0.25), 3), "q75": round(D.intra.quantile(0.75), 3), "ret": round(D.ret.mean(), 3), "up": round((D.ret > 0).mean() * 100, 1),
         "hi": round(D.hi.mean(), 3), "lo": round(D.lo.mean(), 3), "back": pct(D.back), "fillgap": pct(D.fillgap),
         "fill5": pct(D.fill5), "fill20": pct(D.fill20), "nxt": round(D.nxt.mean(), 3), "nxt_up": round((D.nxt.dropna() > 0).mean() * 100, 1)}
    o["flip"] = round(((D.gap > 0) & (D.ret < 0)).sum() / max((D.gap > 0).sum(), 1) * 100, 1) if (D.gap > 0).any() else None   # 高开翻绿
    o["red"] = round(((D.gap < 0) & (D.ret > 0)).sum() / max((D.gap < 0).sum(), 1) * 100, 1) if (D.gap < 0).any() else None    # 低开翻红
    if base is not None and len(D) >= 5:
        o["p_intra"] = round(float(stats.mannwhitneyu(D.intra, base.intra).pvalue), 4)
        o["p_nxt"] = round(float(stats.mannwhitneyu(D.nxt.dropna(), base.nxt.dropna()).pvalue), 4)
    return o


def block(D):
    out = {"all": stat(D), "types": {}}
    for k in TYPES:
        x = D[D.t == k]; o = stat(x, D[D.t != k])
        if o:
            o["share"] = round(len(x) / len(D) * 100, 1)
        out["types"][k] = o
    return out


res = {"asof": ASOF}
M = d[(d.index >= "2023-01-01") & ~SHOCK]
R = d[(d.index < "2023-01-01")]
res["main"], res["ref"] = block(M), block(R)
# 开盘幅度分档
bins = [-99, -1, -0.5, -0.2, 0, 0.2, 0.5, 1, 99]
lab = ["≤-1%", "-1~-0.5%", "-0.5~-0.2%", "-0.2~0%", "0~0.2%", "0.2~0.5%", "0.5~1%", "≥1%"]
res["bucket"] = {}
for k, D in (("main", M), ("ref", R)):
    c = pd.cut(D.gap, bins, labels=lab)
    res["bucket"][k] = {"labels": lab, "rows": [stat(D[c == l]) for l in lab]}
# 跳空 vs 普通（同样幅度下，跳不跳空有没有区别）：只比 0.2%~1% 的开盘
for k, D in (("main", M),):
    s = {}
    for side, cond in (("up", (D.gap >= 0.2) & (D.gap < 1)), ("dn", (D.gap <= -0.2) & (D.gap > -1))):
        x = D[cond]
        g = x[x.t.str.startswith("跳空")]; n = x[~x.t.str.startswith("跳空")]
        s[side] = {"gap": stat(g), "plain": stat(n), "p": round(float(stats.mannwhitneyu(g.intra, n.intra).pvalue), 4) if len(g) > 4 and len(n) > 4 else None}
    res["same_size"] = s
# 行情阶段
res["reg"] = {}
for g, ks in GRP.items():
    m = np.zeros(len(d), bool)
    for k, nm, a, b in REG:
        if k in ks:
            m |= (d.index >= a) & (d.index <= b)
    res["reg"][g] = block(d[m & ~SHOCK])
res["reg_each"] = {}
for k, nm, a, b in REG:
    res["reg_each"][nm] = block(d[(d.index >= a) & (d.index <= b) & ~SHOCK])
# 年度
res["years"] = {int(y): {k: (None if (g := D[D.t == k]).empty else [int(len(g)), round(g.intra.mean(), 3), round((g.intra > 0).mean() * 100, 1)]) for k in TYPES}
                for y, D in d[~SHOCK].groupby(d[~SHOCK].index.year)}
# 行情阶段的显著性：某阶段某类开盘的盘中涨跌 vs 其他阶段同类开盘、vs 本阶段其他开盘
def _mask(ks):
    m = np.zeros(len(d), bool)
    for k, nm, a, b in REG:
        if k in ks:
            m |= (d.index >= a) & (d.index <= b)
    return m & ~SHOCK
res["reg_p"] = {}
for typ in TYPES:
    for g, ks in GRP.items():
        x = d[_mask(ks) & (d.t == typ).values]
        oth = d[_mask(["r1", "r2", "r3", "r4", "r5"]) & ~_mask(ks) & (d.t == typ).values]
        base = d[_mask(ks) & (d.t != typ).values]
        res["reg_p"][typ + "|" + g] = [round(float(stats.mannwhitneyu(x.intra, oth.intra).pvalue), 3) if g != "此前（参考）" else None,
                                       round(float(stats.mannwhitneyu(x.intra, base.intra).pvalue), 3)]
json.dump(res, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)

K = ["n", "share", "gap", "intra", "intra_up", "ret", "up", "hi", "lo", "back", "fillgap", "fill5", "fill20", "flip", "red", "nxt", "nxt_up", "p_intra", "p_nxt"]
for per in ("main", "ref"):
    print("==", per, "all", [res[per]["all"].get(x) for x in K])
    for k in TYPES:
        print("  ", k, [res[per]["types"][k].get(x) for x in K])
print("bucket main"); [print("  ", l, [r.get(x) for x in ["n", "intra", "intra_up", "ret", "up", "back", "flip", "red"]]) for l, r in zip(lab, res["bucket"]["main"]["rows"])]
print("same_size", json.dumps({s: {"g": [v["gap"]["n"], v["gap"]["intra"]], "p": [v["plain"]["n"], v["plain"]["intra"]], "pv": v["p"]} for s, v in res["same_size"].items()}, ensure_ascii=False))
for g in GRP:
    print("REG", g, res["reg"][g]["all"]["n"], {k: [res["reg"][g]["types"][k][x] for x in ["n", "intra", "intra_up", "ret", "up", "flip", "red", "back"]] for k in TYPES})
for g in res["reg_each"]:
    print("EACH", g, {k: (res["reg_each"][g]["types"][k] or {}).get("intra") for k in TYPES})
print("years", res["years"])

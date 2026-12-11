# 日历效应研究：节前节后效应、月末季末效应。数据复用交割日研究的缓存（三大指数日线、全 A 涨跌家数）。
# 输出 results_holiday.json、results_month.json
import os, json, pickle, sys
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(os.path.dirname(HERE), "delivery-day", "cache")
idx = pickle.load(open(os.path.join(C, "idx.pkl"), "rb"))
br = pickle.load(open(os.path.join(C, "breadth.pkl"), "rb"))
br["ratio"] = br["up"] / (br["up"] + br["down"]) * 100
N = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
CL = pd.DataFrame({c: d["close"] for c, d in idx.items()})
R = CL.pct_change() * 100
ALL = R.index
days = ALL[ALL >= "2015-01-01"]
MAIN = pd.Timestamp("2023-01-01")
ASOF = str(days[-1].date())


def cmp(a, b):
    a, b = pd.Series(a).dropna(), pd.Series(b).dropna()
    if len(a) < 3:
        return None
    return {"n": int(len(a)), "mean": round(a.mean(), 3), "up": round((a > 0).mean() * 100, 1), "big": round((a <= -1).mean() * 100, 1),
            "b_mean": round(b.mean(), 3), "b_up": round((b > 0).mean() * 100, 1), "b_big": round((b <= -1).mean() * 100, 1),
            "p": round(float(stats.mannwhitneyu(a, b).pvalue), 3)}


def bcmp(a, b):
    a, b = br.reindex(a).dropna(), br.reindex(b).dropna()
    if len(a) < 3:
        return None
    f = lambda x: {"n": int(len(x)), "ratio": round(x["ratio"].mean(), 1), "up": int(round(x["up"].mean())), "down": int(round(x["down"].mean())),
                   "weak": round((x["down"] > x["up"]).mean() * 100, 1), "med": round(x["med"].mean(), 2)}
    return {"ev": f(a), "base": f(b), "p": round(float(stats.mannwhitneyu(a["ratio"], b["ratio"]).pvalue), 3)}


def block(ev, lo, hi, excl=None):
    """ev 事件日；基准 = 同期其他交易日（再去掉 excl）"""
    all_ = days[(days >= lo) & (days < hi)]
    e = ev[(ev >= lo) & (ev < hi)]
    base = all_.difference(e)
    if excl is not None:
        base = base.difference(excl)
    return {"idx": {c: cmp(R.loc[e, c], R.loc[base, c]) for c in N}, "breadth": bcmp(e, base)}


def cum(anchor, a, b):
    """从 anchor 位置 a 到 b（含）的累计涨跌，按上证/创业板"""
    out = {c: [] for c in N}
    for x in anchor:
        i = ALL.get_loc(x)
        if i + a - 1 < 0 or i + b >= len(ALL):
            continue
        for c in N:
            out[c].append((CL[c].iloc[i + b] / CL[c].iloc[i + a - 1] - 1) * 100)
    return out


def roll(n, lo, hi):
    s = {c: ((CL[c] / CL[c].shift(n) - 1) * 100) for c in N}
    return {c: s[c][(s[c].index >= lo) & (s[c].index < hi)].dropna() for c in N}


PERIODS = [("main", MAIN, pd.Timestamp("2099-01-01")), ("ref", pd.Timestamp("2015-01-01"), MAIN)]

# ================= 节前节后 =================
H = []
for i in range(1, len(ALL)):
    d0, d1 = ALL[i - 1], ALL[i]
    wk = pd.bdate_range(d0 + pd.Timedelta(days=1), d1 - pd.Timedelta(days=1))
    if len(wk) == 0 or d1 < pd.Timestamp("2015-01-05"):
        continue
    gap = (d1 - d0).days - 1
    s = d0 + pd.Timedelta(days=1)
    rng = pd.date_range(s, d1 - pd.Timedelta(days=1))
    md = {(x.month, x.day) for x in rng}
    if (10, 1) in md:
        name = "国庆"
    elif (5, 1) in md:
        name = "劳动节"
    elif (1, 1) in md:
        name = "元旦"
    elif s.month in (1, 2) and gap >= 5:
        name = "春节"
    elif s.month == 4:
        name = "清明"
    elif s.month in (5, 6):
        name = "端午"
    elif s.month == 9:
        name = "中秋"
    else:
        name = "其他"
    H.append({"pre": d0, "post": d1, "name": name, "gap": gap, "long": name in ("春节", "国庆")})
H = pd.DataFrame(H)
H = H[H.post <= days[-1]]
# 2024 年国庆：节前 9-24 起国家密集出台大利好、节后首日暴涨，属于政策冲击而不是节日效应 → 剔除这一次国庆；
# 冲击期间（2024-09-24 至 2024-10-14）的交易日也不进「平时」基准
H["excl"] = (H.name == "国庆") & (H.pre.dt.year == 2024)
SHOCK = ALL[(ALL >= "2024-09-24") & (ALL <= "2024-10-14")]
hol_excl = pd.DatetimeIndex(H.pre).union(pd.DatetimeIndex(H.post)).union(SHOCK)
HA = H; H = H[~H.excl]
pre = pd.DatetimeIndex(H.pre); post = pd.DatetimeIndex(H.post)

out = {"asof": ASOF, "list": [], "pre": {}, "post": {}, "window": {}, "by": {}, "cum": {}, "year": {}}
for per, lo, hi in PERIODS:
    out["pre"][per] = block(pre, lo, hi, hol_excl)
    out["post"][per] = block(post, lo, hi, hol_excl)
# 稳健性：去掉 2025 年清明节后第一天（2025-04-07 关税冲击，上证 -7.34%）
out["post_x0407"] = block(post.difference(pd.DatetimeIndex(["2025-04-07"])), MAIN, pd.Timestamp("2099-01-01"), hol_excl)
# 前后 5 天（节前 -5..-1，节后 +1..+5）
hm = H[H.pre >= MAIN]
for off in list(range(-5, 0)) + list(range(1, 6)):
    dd = []
    for _, r in hm.iterrows():
        i = ALL.get_loc(r.pre if off < 0 else r.post) + (off + 1 if off < 0 else off - 1)
        if 0 <= i < len(ALL):
            dd.append(ALL[i])
    dd = pd.DatetimeIndex(dd)
    out["window"][off] = {**{c: round(R.loc[dd, c].mean(), 3) for c in N}, **{c + "_up": round((R.loc[dd, c] > 0).mean() * 100, 1) for c in N},
                          "ratio": round(br.reindex(dd)["ratio"].mean(), 1), "n": len(dd)}
mb = days[days >= MAIN].difference(hol_excl)        # 平时：不含节前最后一天、节后第一天和 9·24 行情
out["base_day"] = {**{c: round(R.loc[mb, c].mean(), 3) for c in N}, **{c + "_up": round((R.loc[mb, c] > 0).mean() * 100, 1) for c in N},
                   "ratio": round(br.reindex(mb)["ratio"].mean(), 1)}
# 节前 5 天累计、节后 5 天累计 vs 任意 5 天
r5 = roll(5, MAIN, pd.Timestamp("2099-01-01"))
r5 = {c: v[~v.index.isin(SHOCK)] for c, v in r5.items()}
for lab, anc, a, b in [("节前5天", pd.DatetimeIndex(hm.pre), -4, 0), ("节后5天", pd.DatetimeIndex(hm.post), 0, 4)]:
    cc = cum(anc, a, b)
    out["cum"][lab] = {c: {"n": len(cc[c]), "mean": round(np.mean(cc[c]), 2), "up": round(np.mean(np.array(cc[c]) > 0) * 100),
                           "b_mean": round(r5[c].mean(), 2), "b_up": round((r5[c] > 0).mean() * 100), "p": round(float(stats.mannwhitneyu(cc[c], r5[c]).pvalue), 3)} for c in N}
# 长假 / 短假（2023 起）
for lab, sub in [("长假（春节、国庆）", hm[hm.long]), ("短假", hm[~hm.long])]:
    out["by"][lab] = {"pre": block(pd.DatetimeIndex(sub.pre), MAIN, pd.Timestamp("2099-01-01"), hol_excl),
                      "post": block(pd.DatetimeIndex(sub.post), MAIN, pd.Timestamp("2099-01-01"), hol_excl)}
for nm in ["春节", "国庆", "劳动节", "清明", "端午", "中秋", "元旦"]:
    sub = hm[hm.name == nm]
    out["by"][nm] = {"n": len(sub), "pre": round(R.loc[pd.DatetimeIndex(sub.pre), "sh000001"].mean(), 2), "post": round(R.loc[pd.DatetimeIndex(sub.post), "sh000001"].mean(), 2),
                     "pre_cy": round(R.loc[pd.DatetimeIndex(sub.pre), "sz399006"].mean(), 2), "post_cy": round(R.loc[pd.DatetimeIndex(sub.post), "sz399006"].mean(), 2),
                     "pre_kc": round(R.loc[pd.DatetimeIndex(sub.pre), "sh000680"].mean(), 2), "post_kc": round(R.loc[pd.DatetimeIndex(sub.post), "sh000680"].mean(), 2),
                     "pre_r": round(br.reindex(pd.DatetimeIndex(sub.pre))["ratio"].mean(), 1), "post_r": round(br.reindex(pd.DatetimeIndex(sub.post))["ratio"].mean(), 1)}
for y in range(2015, 2027):
    sub = H[H.pre.dt.year == y]; bb = days[days.year == y].difference(hol_excl)
    out["year"][y] = {"n": len(sub), "pre": round(R.loc[pd.DatetimeIndex(sub.pre), "sh000001"].mean(), 2), "pre_up": round((R.loc[pd.DatetimeIndex(sub.pre), "sh000001"] > 0).mean() * 100),
                      "post": round(R.loc[pd.DatetimeIndex(sub.post), "sh000001"].mean(), 2), "post_up": round((R.loc[pd.DatetimeIndex(sub.post), "sh000001"] > 0).mean() * 100),
                      "base": round(R.loc[bb, "sh000001"].mean(), 2)}
for _, r in HA[HA.pre >= MAIN].iterrows():
    b0, b1 = br.loc[r.pre] if r.pre in br.index else None, br.loc[r.post] if r.post in br.index else None
    out["list"].append({"name": r["name"], "pre": str(r.pre.date()), "post": str(r.post.date()), "gap": int(r.gap), "excl": bool(r.excl),
                        **{"pre_" + c: round(R.loc[r.pre, c], 2) for c in N}, **{"post_" + c: round(R.loc[r.post, c], 2) for c in N},
                        "pre_r": round(b0["ratio"], 1) if b0 is not None else None, "post_r": round(b1["ratio"], 1) if b1 is not None else None})
json.dump(out, open(os.path.join(HERE, "results_holiday.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)

# ================= 月末季末 =================
s = pd.Series(ALL, index=ALL)
last = pd.DatetimeIndex(s.groupby([ALL.year, ALL.month]).max().values)
first = pd.DatetimeIndex(s.groupby([ALL.year, ALL.month]).min().values)
last = last[(last >= "2015-01-01") & (last < days[-1])]          # 本月还没结束的不算
first = first[first >= "2015-02-01"]
mex = last.union(first).union(SHOCK)                              # 2024-09-24 至 10-14 不进「平时」
last, first = last.difference(SHOCK), first.difference(SHOCK)     # 2024-09-30 月末、2024-10-08 月初不计入
q = lambda ix, ms: ix[ix.month.isin(ms)]
M = {"asof": ASOF, "last": {}, "first": {}, "kind": {}, "window": {}, "cum": {}, "year": {}, "excl": {}}
for per, lo, hi in PERIODS:
    M["last"][per] = block(last, lo, hi, mex)
    M["first"][per] = block(first, lo, hi, mex)
for lab, ms in [("普通月末", [1, 2, 4, 5, 7, 8, 10, 11]), ("季末（3、9 月）", [3, 9]), ("半年末、年末（6、12 月）", [6, 12])]:
    M["kind"][lab] = {"last": block(q(last, ms), MAIN, pd.Timestamp("2099-01-01"), mex),
                      "first": block(first[[(d - pd.DateOffset(months=1)).month in ms for d in first]], MAIN, pd.Timestamp("2099-01-01"), mex)}
lm = last[last >= MAIN]
for off in list(range(-5, 0)) + list(range(1, 6)):
    dd = []
    for x in lm:
        i = ALL.get_loc(x) + (off + 1 if off < 0 else off)
        if 0 <= i < len(ALL):
            dd.append(ALL[i])
    dd = pd.DatetimeIndex(dd)
    M["window"][off] = {**{c: round(R.loc[dd, c].mean(), 3) for c in N}, **{c + "_up": round((R.loc[dd, c] > 0).mean() * 100, 1) for c in N},
                        "ratio": round(br.reindex(dd)["ratio"].mean(), 1), "n": len(dd)}
mbm = days[days >= MAIN].difference(mex)            # 平时：不含月末最后一天、月初第一天和 9·24 行情
M["base_day"] = {**{c: round(R.loc[mbm, c].mean(), 3) for c in N}, **{c + "_up": round((R.loc[mbm, c] > 0).mean() * 100, 1) for c in N},
                 "ratio": round(br.reindex(mbm)["ratio"].mean(), 1)}
for lab, anc, a, b in [("月末5天", lm, -4, 0), ("月初5天", lm, 1, 5)]:
    cc = cum(anc, a, b)
    M["cum"][lab] = {c: {"n": len(cc[c]), "mean": round(np.mean(cc[c]), 2), "up": round(np.mean(np.array(cc[c]) > 0) * 100),
                         "b_mean": round(r5[c].mean(), 2), "b_up": round((r5[c] > 0).mean() * 100), "p": round(float(stats.mannwhitneyu(cc[c], r5[c]).pvalue), 3)} for c in N}
# 去掉同时是节前最后一天的月末（4/30、9/30 等）
M["excl"]["非节前月末"] = block(lm.difference(pre), MAIN, pd.Timestamp("2099-01-01"), mex)
M["excl"]["节前月末"] = {"n": len(lm.intersection(pre)), "mean": round(R.loc[lm.intersection(pre), "sh000001"].mean(), 2)}
for y in range(2015, 2027):
    l = last[last.year == y]; f = first[first.year == y]; bb = days[days.year == y].difference(mex)
    M["year"][y] = {"n": len(l), "last": round(R.loc[l, "sh000001"].mean(), 2), "last_up": round((R.loc[l, "sh000001"] > 0).mean() * 100),
                    "first": round(R.loc[f, "sh000001"].mean(), 2), "first_up": round((R.loc[f, "sh000001"] > 0).mean() * 100), "base": round(R.loc[bb, "sh000001"].mean(), 2),
                    "last_r": round(br.reindex(l)["ratio"].mean(), 1) if br.reindex(l)["ratio"].notna().any() else None,
                    "first_r": round(br.reindex(f)["ratio"].mean(), 1) if br.reindex(f)["ratio"].notna().any() else None}
json.dump(M, open(os.path.join(HERE, "results_month.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)

if "-q" in sys.argv:
    sys.exit()
pr = lambda t, o: print(t, {N[c]: (o["idx"][c]["n"], o["idx"][c]["mean"], o["idx"][c]["up"], o["idx"][c]["big"], "|", o["idx"][c]["b_mean"], o["idx"][c]["b_up"], o["idx"][c]["b_big"], "p", o["idx"][c]["p"]) for c in N},
                        "家数", (o["breadth"]["ev"], o["breadth"]["base"]["ratio"], o["breadth"]["p"]) if o["breadth"] else None)
print(H[H.pre >= MAIN].name.value_counts().to_dict())
for k in ["pre", "post"]:
    for per in ["main", "ref"]:
        pr(f"节{k} {per}", out[k][per])
print("window", {o: (v["sh000001"], v["sz399006"], v["ratio"]) for o, v in out["window"].items()})
print("cum", out["cum"])
for lab in ["长假（春节、国庆）", "短假"]:
    pr(lab + " pre", out["by"][lab]["pre"]); pr(lab + " post", out["by"][lab]["post"])
print({k: v for k, v in out["by"].items() if "n" in v})
print("year", out["year"])
print("\n===== 月末")
for k in ["last", "first"]:
    for per in ["main", "ref"]:
        pr(f"{k} {per}", M[k][per])
for lab, v in M["kind"].items():
    pr(lab + " last", v["last"]); pr(lab + " first", v["first"])
print("window", {o: (v["sh000001"], v["sz399006"], v["ratio"]) for o, v in M["window"].items()})
print("cum", M["cum"]); pr("非节前月末", M["excl"]["非节前月末"]); print(M["excl"]["节前月末"]); print("year", M["year"])

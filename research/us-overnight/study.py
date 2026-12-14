# 美股隔夜大跌，A 股第二天跟跌吗 → results.json
# A 股某天 D 的「隔夜美股」= 上一个 A 股交易日（含）到 D 之前所有美股交易日的累计涨跌（美股收盘在北京时间凌晨，A 股开盘前已知）
import os, json, pickle
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(os.path.dirname(HERE), "delivery-day", "cache")
idx = pickle.load(open(os.path.join(C, "idx.pkl"), "rb"))
br = pickle.load(open(os.path.join(C, "breadth.pkl"), "rb"))
br["ratio"] = br["up"] / (br["up"] + br["down"]) * 100
us = pickle.load(open(os.path.join(HERE, "cache", "us.pkl"), "rb"))
N = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
CL = pd.DataFrame({c: idx[c]["close"] for c in N}); OP = pd.DataFrame({c: idx[c]["open"] for c in N})
ALL = CL.index
PC = CL.shift(1)
GAP = (OP / PC - 1) * 100            # 开盘跳空
RET = (CL / PC - 1) * 100            # 收盘涨跌
INTRA = (CL / OP - 1) * 100          # 开盘到收盘
NEXT3 = (CL.shift(-3) / CL - 1) * 100   # 之后 3 个交易日
SHOCK = ALL[(ALL >= "2024-09-24") & (ALL <= "2024-10-14")]
MAIN, START = pd.Timestamp("2023-01-01"), pd.Timestamp("2015-01-01")
ASOF = str(ALL[-1].date())

U = {}
for k, c in [("spx", "us.INX"), ("ndx", "us.IXIC")]:
    s = us[c]["close"]; u_ret = s.pct_change()
    vals = []
    for i in range(1, len(ALL)):
        m = (u_ret.index >= ALL[i - 1]) & (u_ret.index < ALL[i])
        vals.append((np.prod(1 + u_ret[m].values) - 1) * 100 if m.any() else np.nan)
    U[k] = pd.Series([np.nan] + vals, index=ALL)
U = pd.DataFrame(U)
U["worst"] = U[["spx", "ndx"]].min(axis=1)


def per(lo, hi):
    ok = (ALL >= lo) & (ALL < hi) & ~ALL.isin(SHOCK) & U.worst.notna().values
    return ALL[ok]


def cmp(ev, base, M=RET):
    out = {}
    for c in N:
        a, b = M.loc[ev, c].dropna(), M.loc[base, c].dropna()
        if len(a) < 5:
            out[c] = None; continue
        out[c] = {"n": int(len(a)), "mean": round(a.mean(), 3), "up": round((a > 0).mean() * 100, 1), "big": round((a < -1).mean() * 100, 1),
                  "b_mean": round(b.mean(), 3), "b_up": round((b > 0).mean() * 100, 1), "b_big": round((b < -1).mean() * 100, 1),
                  "p": round(float(stats.mannwhitneyu(a, b).pvalue), 4)}
    return out


def bcmp(ev, base):
    a, b = br.reindex(ev).dropna(), br.reindex(base).dropna()
    if len(a) < 5:
        return None
    return {"n": int(len(a)), "ratio": round(a.ratio.mean(), 1), "b_ratio": round(b.ratio.mean(), 1),
            "weak": round((a.down > a.up).mean() * 100, 1), "b_weak": round((b.down > b.up).mean() * 100, 1),
            "p": round(float(stats.mannwhitneyu(a.ratio, b.ratio).pvalue), 4)}


def block(days, cond):
    ev = days[cond.reindex(days).fillna(False).values]
    base = days[~cond.reindex(days).fillna(False).values]
    return {"n": int(len(ev)), "gap": cmp(ev, base, GAP), "ret": cmp(ev, base, RET), "intra": cmp(ev, base, INTRA),
            "next3": cmp(ev, base, NEXT3), "breadth": bcmp(ev, base)}


res = {"asof": ASOF, "periods": {}}
for pk, (lo, hi) in {"main": (MAIN, pd.Timestamp("2099-01-01")), "ref": (START, MAIN)}.items():
    D = per(lo, hi)
    r = {"days": int(len(D))}
    r["drop1"] = block(D, U.worst <= -1)                     # 标普或纳指跌超 1%
    r["drop2"] = block(D, U.worst <= -2)
    r["drop1_only"] = block(D, (U.worst <= -1) & (U.worst > -2))
    r["up1"] = block(D, U[["spx", "ndx"]].max(axis=1) >= 1)    # 对照：美股大涨
    r["spx1"] = block(D, U.spx <= -1); r["ndx1"] = block(D, U.ndx <= -1); r["ndx2"] = block(D, U.ndx <= -2)
    # 分档：纳指隔夜涨跌 → A 股当天
    bins = [-99, -2, -1, -0.5, 0, 0.5, 1, 2, 99]
    lab = ["≤-2%", "-2~-1%", "-1~-0.5%", "-0.5~0%", "0~0.5%", "0.5~1%", "1~2%", "≥2%"]
    cut = pd.cut(U.ndx.reindex(D), bins, labels=lab)
    r["bucket"] = {"labels": lab, "n": [int((cut == l).sum()) for l in lab]}
    for c in N:
        r["bucket"][c] = {"gap": [round(GAP.loc[D[cut == l], c].mean(), 3) for l in lab],
                          "ret": [round(RET.loc[D[cut == l], c].mean(), 3) for l in lab],
                          "up": [round((RET.loc[D[cut == l], c].dropna() > 0).mean() * 100, 1) for l in lab]}
    r["corr"] = {c: {"gap": round(float(np.corrcoef(U.ndx.reindex(D), GAP.loc[D, c].fillna(0))[0, 1]), 3) if GAP.loc[D, c].notna().sum() > 30 else None,
                     "ret": round(float(stats.spearmanr(U.ndx.reindex(D), RET.loc[D, c], nan_policy="omit")[0]), 3)} for c in N}
    # A 股自身行情：上证前一天在 20 日线上/下
    ma = CL["sh000001"].rolling(20).mean(); above = (CL["sh000001"] > ma).shift(1)
    dd = U.worst <= -1
    r["state"] = {k: block(D[(above.reindex(D) == v).values], dd) for k, v in [("above", True), ("below", False)]}
    # 年度
    r["years"] = {}
    for y in sorted(set(D.year)):
        Dy = D[D.year == y]
        e = Dy[(U.worst.reindex(Dy) <= -1).values]; b = Dy[(U.worst.reindex(Dy) > -1).values]
        r["years"][int(y)] = {"n": int(len(e)), **{c: [round(RET.loc[e, c].mean(), 2) if RET.loc[e, c].notna().sum() else None,
                                                     round(RET.loc[b, c].mean(), 2) if RET.loc[b, c].notna().sum() else None] for c in N}}
    res["periods"][pk] = r

# 明细（2023 起，标普或纳指跌超 2%）
D = per(MAIN, pd.Timestamp("2099-01-01"))
ev = D[(U.worst.reindex(D) <= -2).values]
res["list"] = [{"d": str(d.date()), "spx": round(U.spx[d], 2), "ndx": round(U.ndx[d], 2),
                **{c: [None if pd.isna(GAP.at[d, c]) else round(GAP.at[d, c], 2), None if pd.isna(RET.at[d, c]) else round(RET.at[d, c], 2)] for c in N}}
               for d in ev]
json.dump(res, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

m = res["periods"]["main"]
for k in ["drop1", "drop2", "drop1_only", "up1", "spx1", "ndx1", "ndx2"]:
    b = m[k]
    print(k, b["n"], {N[c][:2]: (b["gap"][c]["mean"], b["gap"][c]["b_mean"], b["ret"][c]["mean"], b["ret"][c]["b_mean"], b["ret"][c]["up"], b["ret"][c]["b_up"], b["ret"][c]["p"]) for c in N if b["ret"][c]},
          "intra", {N[c][:2]: (b["intra"][c]["mean"], b["intra"][c]["b_mean"], b["intra"][c]["p"]) for c in N if b["intra"][c]},
          "n3", {N[c][:2]: (b["next3"][c]["mean"], b["next3"][c]["b_mean"]) for c in N if b["next3"][c]}, "br", b["breadth"])
print("bucket", json.dumps(m["bucket"], ensure_ascii=False))
print("corr", m["corr"])
for k in ["above", "below"]:
    b = m["state"][k]; print(k, b["n"], {N[c][:2]: (b["ret"][c]["mean"], b["ret"][c]["b_mean"], b["ret"][c]["p"]) for c in N if b["ret"][c]})
print("years", m["years"])
r = res["periods"]["ref"]
for k in ["drop1", "drop2"]:
    b = r[k]; print("REF", k, b["n"], {N[c][:2]: (b["gap"][c]["mean"], b["ret"][c]["mean"], b["ret"][c]["b_mean"], b["ret"][c]["p"]) for c in N if b["ret"][c]})

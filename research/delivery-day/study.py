# 交割日研究 · 计算：交割日当天三大指数涨跌、上涨/下跌家数，对照普通日子和同星期几；前后 5 天；季月；分时期
import os, json, pickle
import pandas as pd, numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(HERE, "cache")
idx = pickle.load(open(os.path.join(C, "idx.pkl"), "rb"))
D = pickle.load(open(os.path.join(C, "days.pkl"), "rb"))
br = pickle.load(open(os.path.join(C, "breadth.pkl"), "rb"))
NAMES = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
KIND = {"fut": "股指期货交割日", "opt": "ETF 期权到期日"}
WD = {"fut": 4, "opt": 2}
MAIN = pd.Timestamp("2023-01-01")

R = pd.DataFrame({c: d["close"].pct_change() * 100 for c, d in idx.items()}).iloc[1:]
R = R[R.index >= "2015-01-01"]
br = br.copy(); br["ratio"] = br["up"] / (br["up"] + br["down"]) * 100
days = R.index


def cmp(a, b):
    a, b = pd.Series(a).dropna(), pd.Series(b).dropna()
    if len(a) < 3:
        return None
    return {"n": int(len(a)), "mean": round(a.mean(), 3), "med": round(a.median(), 3), "up": round((a > 0).mean() * 100, 1),
            "big": round((a <= -1).mean() * 100, 1), "b_n": int(len(b)), "b_mean": round(b.mean(), 3), "b_up": round((b > 0).mean() * 100, 1),
            "b_big": round((b <= -1).mean() * 100, 1), "p": round(float(stats.mannwhitneyu(a, b).pvalue), 3)}


def bcmp(a, b):
    """家数：上涨占比、上涨家数、下跌家数、跌多于涨的天数比例"""
    a, b = br.reindex(a).dropna(), br.reindex(b).dropna()
    if len(a) < 3:
        return None
    f = lambda x: {"n": int(len(x)), "ratio": round(x["ratio"].mean(), 1), "up": round(x["up"].mean()), "down": round(x["down"].mean()),
                   "weak": round((x["down"] > x["up"]).mean() * 100, 1), "med": round(x["med"].mean(), 2), "lim_dn": round(x["lim_dn"].median())}
    o = {"ev": f(a), "base": f(b), "p": round(float(stats.mannwhitneyu(a["ratio"], b["ratio"]).pvalue), 3)}
    return o


out = {"asof": str(days[-1].date()), "kinds": {}, "events": [], "window": {}, "period": {}, "quarter": {}, "yearly": {}}
for k in KIND:
    ev = pd.DatetimeIndex(D[D.kind == k].date)
    ev = ev[ev.isin(days)]
    for per, lo in [("main", MAIN), ("ref", pd.Timestamp("2015-01-01"))]:
        hi = pd.Timestamp("2099-01-01") if per == "main" else MAIN
        e = ev[(ev >= lo) & (ev < hi)]; all_ = days[(days >= lo) & (days < hi)]
        base = all_.difference(ev)
        same = base[base.weekday == WD[k]]
        o = {"idx": {c: {"all": cmp(R.loc[e, c], R.loc[base, c]), "wd": cmp(R.loc[e, c], R.loc[same, c])} for c in NAMES}}
        o["breadth"] = {"all": bcmp(e, base), "wd": bcmp(e, same)}
        out["kinds"].setdefault(k, {})[per] = o
    # 前后 5 个交易日（2023 起）
    e = ev[ev >= MAIN]; pos = [days.get_loc(x) for x in e]
    w = {}
    for off in range(-5, 6):
        ii = [p + off for p in pos if 0 <= p + off < len(days)]
        dd = days[ii]
        w[off] = {**{c: round(R.loc[dd, c].mean(), 3) for c in NAMES}, **{c + "_up": round((R.loc[dd, c] > 0).mean() * 100, 1) for c in NAMES},
                  "ratio": round(br.reindex(dd)["ratio"].mean(), 1), "n": len(dd)}
    out["window"][k] = w
    # 季月 vs 非季月（2023 起）
    q = set(D[(D.kind == k) & D.quarter].date)
    base = days[days >= MAIN].difference(ev)
    out["quarter"][k] = {lab: {"idx": {c: cmp(R.loc[ee, c], R.loc[base, c]) for c in NAMES}, "breadth": bcmp(ee, base)}
                         for lab, ee in [("季月", e[e.isin(q)]), ("非季月", e[~e.isin(q)])]}
    # 按年（参考）
    out["yearly"][k] = {}
    for y in range(2015, 2027):
        ee = ev[ev.year == y]; bb = days[days.year == y].difference(ev)
        out["yearly"][k][y] = {c: {"mean": round(R.loc[ee, c].mean(), 2), "b": round(R.loc[bb, c].mean(), 2), "up": round((R.loc[ee, c] > 0).mean() * 100)} for c in NAMES}
        out["yearly"][k][y]["n"] = len(ee)
        rb = br.reindex(ee).dropna()
        out["yearly"][k][y]["ratio"] = round(rb["ratio"].mean(), 1) if len(rb) else None
    for x in e:
        b = br.loc[x] if x in br.index else None
        out["events"].append({"date": str(x.date()), "kind": k, "q": x in q, **{c: round(R.loc[x, c], 2) for c in NAMES},
                              "up": int(b["up"]) if b is not None else None, "down": int(b["down"]) if b is not None else None})

# 交割日前一天（对照：同星期几的其他日子，去掉交割日和前一天）；按年；2015-2022 参考
out["t1"] = {}; out["byyear"] = {}
for k in KIND:
    ev = pd.DatetimeIndex(D[D.kind == k].date); ev = ev[ev.isin(days)]
    for per, lo, hi in [("main", MAIN, pd.Timestamp("2099-01-01")), ("ref", pd.Timestamp("2015-01-01"), MAIN)]:
        e = ev[(ev >= lo) & (ev < hi)]; dd = days[[days.get_loc(x) - 1 for x in e]]
        base = days[(days >= lo) & (days < hi)].difference(dd).difference(e)
        wd = base[base.weekday == pd.Series(dd.weekday).mode()[0]]
        out["t1"].setdefault(k, {})[per] = {"idx": {c: {"all": cmp(R.loc[dd, c], R.loc[base, c]), "wd": cmp(R.loc[dd, c], R.loc[wd, c])} for c in NAMES},
                                            "breadth": {"all": bcmp(dd, base), "wd": bcmp(dd, wd)}}
    out["byyear"][k] = {}
    for y in range(2015, 2027):
        e = ev[ev.year == y]; dd = days[[days.get_loc(x) - 1 for x in e]]; base = days[days.year == y].difference(e).difference(dd)
        rr = br.reindex(base).dropna()["ratio"]
        out["byyear"][k][y] = {"n": len(e), "t0": round(R.loc[e, "sh000001"].mean(), 2), "t0_up": round((R.loc[e, "sh000001"] > 0).mean() * 100),
                               "t1": round(R.loc[dd, "sh000001"].mean(), 2), "t1_up": round((R.loc[dd, "sh000001"] > 0).mean() * 100),
                               "base": round(R.loc[base, "sh000001"].mean(), 2), "base_up": round((R.loc[base, "sh000001"] > 0).mean() * 100),
                               "r0": round(br.reindex(e)["ratio"].mean(), 1) if br.reindex(e)["ratio"].notna().any() else None,
                               "r1": round(br.reindex(dd)["ratio"].mean(), 1) if br.reindex(dd)["ratio"].notna().any() else None,
                               "rb": round(rr.mean(), 1) if len(rr) else None}
mb = days[days >= MAIN]
out["base_day"] = {**{c: round(R.loc[mb, c].mean(), 3) for c in NAMES}, **{c + "_up": round((R.loc[mb, c] > 0).mean() * 100, 1) for c in NAMES}, "ratio": round(br.reindex(mb)["ratio"].mean(), 1)}

json.dump(out, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)

import sys
if "-q" in sys.argv: sys.exit()
# 打印核对
for k in KIND:
    for per in ["main", "ref"]:
        o = out["kinds"][k][per]
        print("\n==", KIND[k], per)
        for c in NAMES:
            for t in ["all", "wd"]:
                x = o["idx"][c][t]; print(f"  {NAMES[c]} vs{t:3s} n={x['n']} mean={x['mean']:+.2f} 上涨{x['up']}% 大跌{x['big']}% | 基准 {x['b_mean']:+.2f} 上涨{x['b_up']}% 大跌{x['b_big']}% p={x['p']}")
        for t in ["all", "wd"]:
            b = o["breadth"][t]
            if b: print(f"  家数 vs{t}: 事件 {b['ev']}  基准 {b['base']} p={b['p']}")
    print("  window", {o: (v["sh000001"], v["sz399006"], v["ratio"]) for o, v in out["window"][k].items()})
    for lab, v in out["quarter"][k].items():
        print("  ", lab, {NAMES[c]: (v['idx'][c]['n'], v['idx'][c]['mean'], v['idx'][c]['up']) for c in NAMES}, v["breadth"]["ev"] if v["breadth"] else None)

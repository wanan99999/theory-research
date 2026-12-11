# 美联储议息次日研究：议息结果公布后第一个 A 股交易日（及公布前一天）三大指数、涨跌家数 vs 其他交易日；
# 按决定（加/降/不变）、是否公布点阵图、当晚美股涨跌、A 股行情状态、时期拆分。输出 results.json
import os, json, pickle, sys
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(HERE, "cache")
idx = pickle.load(open(os.path.join(C, "idx.pkl"), "rb")); br = pickle.load(open(os.path.join(C, "breadth.pkl"), "rb"))
br = br[br.index >= "2021-11-01"]; br["ratio"] = br.up / (br.up + br.down) * 100
E = pickle.load(open(os.path.join(C, "events.pkl"), "rb"))
N = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
CL = pd.DataFrame({c: idx[c]["close"] for c in N}); OP = pd.DataFrame({c: idx[c]["open"] for c in N})
R = CL.pct_change() * 100; GAP = (OP / CL.shift() - 1) * 100; IN = (CL / OP - 1) * 100
ALL = R.index[R.index >= "2015-01-01"]
MAIN = pd.Timestamp("2023-01-01")
SHOCK = ALL[(ALL >= "2024-09-24") & (ALL <= "2024-10-14")]
sh = CL["sh000001"]; ma = sh.rolling(60).mean(); sl = ma / ma.shift(20) - 1
ST = pd.Series(np.select([(sh > ma) & (sl > 0), (sh < ma) & (sl < 0)], ["上行", "下行"], "震荡"), index=CL.index).shift()
E = E[~E.cn.isin(SHOCK)].copy()
E["state"] = E.cn.map(ST)
for c in N:
    E[c] = E.cn.map(R[c]); E[c + "_gap"] = E.cn.map(GAP[c]); E[c + "_in"] = E.cn.map(IN[c]); E[c + "_pre"] = E.cn_prev.map(R[c])
E["ratio"] = E.cn.map(br.ratio); E["up"] = E.cn.map(br.up); E["down"] = E.cn.map(br.down)


def cmp(a, b):
    a, b = pd.Series(a).dropna(), pd.Series(b).dropna()
    if len(a) < 3:
        return None
    return {"n": int(len(a)), "mean": round(a.mean(), 3), "med": round(a.median(), 3), "up": round((a > 0).mean() * 100, 1),
            "big": round((a <= -1).mean() * 100, 1), "bigup": round((a >= 1).mean() * 100, 1), "absm": round(a.abs().mean(), 3),
            "b_mean": round(b.mean(), 3), "b_up": round((b > 0).mean() * 100, 1), "b_big": round((b <= -1).mean() * 100, 1),
            "b_bigup": round((b >= 1).mean() * 100, 1), "b_absm": round(b.abs().mean(), 3),
            "p": round(float(stats.mannwhitneyu(a, b).pvalue), 3), "p_abs": round(float(stats.mannwhitneyu(a.abs(), b.abs()).pvalue), 3)}


def bst(a, b):
    x, y = br.reindex(a).dropna(), br.reindex(b).dropna()
    if len(x) < 3:
        return None
    return {"n": int(len(x)), "ratio": round(x.ratio.mean(), 1), "b_ratio": round(y.ratio.mean(), 1), "weak": round((x.down > x.up).mean() * 100, 1),
            "b_weak": round((y.down > y.up).mean() * 100, 1), "p": round(float(stats.mannwhitneyu(x.ratio, y.ratio).pvalue), 3)}


def grp(ev, lo, hi, S=R, col="cn"):
    base = ALL[(ALL >= lo) & (ALL < hi)].difference(SHOCK)
    d = pd.DatetimeIndex(ev[col]); d = d[(d >= lo) & (d < hi)]
    o = {c: cmp(S.loc[d, c], S.loc[base.difference(d), c]) for c in N}
    o["breadth"] = bst(d, base.difference(d))
    return o


END = pd.Timestamp("2099-01-01"); REF0 = pd.Timestamp("2015-01-01")
EM = E[E.cn >= MAIN]; ER = E[E.cn < MAIN]
O = {"asof": str(ALL[-1].date()), "n_main": int(len(EM)), "n_ref": int(len(ER))}
O["main"] = grp(EM, MAIN, END); O["ref"] = grp(ER, REF0, MAIN)
O["pre"] = grp(EM, MAIN, END, col="cn_prev"); O["pre_ref"] = grp(ER, REF0, MAIN, col="cn_prev")
O["gap"] = grp(EM, MAIN, END, GAP); O["intra"] = grp(EM, MAIN, END, IN)
O["act"] = {a: grp(EM[EM.act == a], MAIN, END) for a in ["加息", "降息", "不变"]}
O["act_ref"] = {a: grp(ER[ER.act == a], REF0, MAIN) for a in ["加息", "降息", "不变"]}
O["sep"] = {k: grp(EM[EM.sep == v], MAIN, END) for k, v in [("有点阵图", True), ("无点阵图", False)]}
O["spx"] = {k: grp(EM[f(EM.spx)], MAIN, END) for k, f in [("美股跌", lambda s: s < 0), ("美股涨", lambda s: s >= 0), ("美股跌超1%", lambda s: s <= -1)]}
O["spx_ref"] = {k: grp(ER[f(ER.spx)], REF0, MAIN) for k, f in [("美股跌", lambda s: s < 0), ("美股涨", lambda s: s >= 0), ("美股跌超1%", lambda s: s <= -1)]}
O["state"] = {s: grp(EM[EM.state == s], MAIN, END) for s in ["上行", "震荡", "下行"]}
# 美股当天涨跌 vs A股次日：相关性（所有交易日 vs 议息日）
spr = (pd.read_csv(os.path.join(HERE, "raw", "sp.csv"), parse_dates=[0], index_col=0).iloc[:, 0].astype(str).replace(".", None).astype(float).dropna().pct_change() * 100)
nx = pd.Series({d: ALL[ALL > d][0] for d in spr.index if (ALL > d).any() and d >= MAIN})
nx = nx[~nx.isin(SHOCK)]
allc = pd.DataFrame({"spx": spr.reindex(nx.index).values, "cn": R["sh000001"].reindex(nx.values).values}).dropna()
O["corr"] = {"all": round(allc.corr().iloc[0, 1], 3), "fomc": round(EM[["spx", "sh000001"]].corr().iloc[0, 1], 3), "n_all": int(len(allc))}
# 美股跌超 1% 的所有晚上（不论是否议息）之后 A 股
d1 = pd.DatetimeIndex(nx[spr.reindex(nx.index) <= -1].values)
O["spx_drop_any"] = cmp(R.loc[d1, "sh000001"], R.loc[ALL[ALL >= MAIN].difference(SHOCK).difference(d1), "sh000001"])
O["year"] = {}
for y in range(2015, 2027):
    e = E[E.cn.dt.year == y]
    if len(e):
        O["year"][y] = {"n": int(len(e)), **{c: round(e[c].mean(), 3) for c in N}, "up": round((e.sh000001 > 0).mean() * 100),
                        "acts": "".join(sorted(set(e.act)))}
O["events"] = [{"us": str(r.us.date()), "cn": str(r.cn.date()), "act": r.act, "bp": int(r.bp), "sep": bool(r.sep), "kind": r.kind,
                "spx": None if pd.isna(r.spx) else float(r.spx), "state": r.state,
                **{c: None if pd.isna(r[c]) else round(float(r[c]), 2) for c in N}, "ratio": None if pd.isna(r.ratio) else round(float(r.ratio), 1),
                "pre": None if pd.isna(r.sh000001_pre) else round(float(r.sh000001_pre), 2)} for _, r in E.iterrows()]
json.dump(O, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)

if "-q" in sys.argv:
    sys.exit()
def pr(t, o):
    if not o: print(t, None); return
    print(t, {N[c][:2]: (x["n"], x["mean"], x["up"], x["big"], x["absm"], "|", x["b_mean"], x["b_up"], x["b_big"], x["b_absm"], "p", x["p"], x["p_abs"]) for c, x in o.items() if c in N and x}, "BR", o["breadth"] and (o["breadth"]["n"], o["breadth"]["ratio"], o["breadth"]["b_ratio"], o["breadth"]["p"]))
print(O["n_main"], O["n_ref"]); pr("MAIN", O["main"]); pr("REF", O["ref"]); pr("PRE", O["pre"]); pr("PRE_REF", O["pre_ref"]); pr("GAP", O["gap"]); pr("IN", O["intra"])
for k in ["act", "act_ref", "sep", "spx", "spx_ref", "state"]:
    for a, v in O[k].items(): pr(k + ":" + a, v)
print("corr", O["corr"], "spx_drop_any", O["spx_drop_any"])
print(O["year"])
print(pd.DataFrame(O["events"])[["us", "cn", "act", "spx", "state", "sh000001", "sz399006", "sh000680", "ratio", "pre"]].tail(34).to_string())

# ---- 对照：其他周四、剔除股指期货交割日前一天；之后几天
dd = pickle.load(open(os.path.join(HERE, "..", "delivery-day", "cache", "days.pkl"), "rb"))
FUT = pd.DatetimeIndex(dd[dd.kind == "fut"].date)
T1 = pd.DatetimeIndex([R.index[R.index.get_loc(d) - 1] for d in FUT if d in R.index])
base = ALL[ALL >= MAIN].difference(SHOCK)
cn = pd.DatetimeIndex(EM.cn)
thu = base[base.weekday == 3].difference(cn)
O["vs_thu"] = {c: cmp(R.loc[cn[cn.weekday == 3], c], R.loc[thu, c]) for c in N}
O["vs_thu"]["breadth"] = bst(cn[cn.weekday == 3], thu)
O["n_thu"] = int((cn.weekday == 3).sum())
cx = cn.difference(T1); bx = base.difference(cn).difference(T1)
O["no_t1"] = {c: cmp(R.loc[cx, c], R.loc[bx, c]) for c in N}; O["no_t1"]["breadth"] = bst(cx, bx)
O["n_t1"] = int(len(cn.intersection(T1)))
O["after"] = {}
for k in [1, 2, 3, 5]:
    pos = [R.index.get_loc(d) for d in cn]
    cum = pd.Series([(CL["sh000001"].iloc[p + k - 1] / CL["sh000001"].iloc[p - 1] - 1) * 100 for p in pos if p + k - 1 < len(CL)])
    evp = set(pos)                                     # 对照：k 日窗口里不含任何议息次日
    allp = [p for p in (R.index.get_loc(d) for d in base) if p + k - 1 < len(CL) and not any(q in evp for q in range(p, p + k))]
    b = pd.Series([(CL["sh000001"].iloc[p + k - 1] / CL["sh000001"].iloc[p - 1] - 1) * 100 for p in allp])
    O["after"][k] = {"mean": round(cum.mean(), 3), "up": round((cum > 0).mean() * 100, 1), "b_mean": round(b.mean(), 3), "b_up": round((b > 0).mean() * 100, 1),
                     "p": round(float(stats.mannwhitneyu(cum, b).pvalue), 3), "n": int(len(cum))}
json.dump(O, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("THU", O["n_thu"], {N[c][:2]: (x["n"], x["mean"], x["up"], x["b_mean"], x["b_up"], x["p"]) for c, x in O["vs_thu"].items() if c in N}, O["vs_thu"]["breadth"])
print("NO_T1", O["n_t1"], {N[c][:2]: (x["n"], x["mean"], x["up"], x["b_mean"], x["b_up"], x["p"]) for c, x in O["no_t1"].items() if c in N}, O["no_t1"]["breadth"])
print("AFTER", O["after"])
for e in O["events"]:
    e["t1"] = pd.Timestamp(e["cn"]) in T1
ov = [e for e in O["events"] if e["t1"] and e["cn"] >= "2023"]
O["t1_overlap"] = {"n": len(ov), "mean": round(float(np.mean([e["sh000001"] for e in ov])), 3), "up": round(100 * np.mean([e["sh000001"] > 0 for e in ov])),
                   "cyb": round(float(np.mean([e["sz399006"] for e in ov])), 3)}
O["no_t1_in"] = {c: cmp(IN.loc[cx, c], IN.loc[bx, c]) for c in N}
O["no_t1_pre"] = {c: cmp(R.loc[pd.DatetimeIndex(EM.cn_prev).difference(T1), c], R.loc[base.difference(pd.DatetimeIndex(EM.cn_prev)), c]) for c in N}
json.dump(O, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("OV", O["t1_overlap"], "NOT1_IN", {c: (x["mean"], x["up"], x["b_up"], x["p"]) for c, x in O["no_t1_in"].items()}, "PRE", {c: (x["mean"], x["up"], x["b_up"], x["p"]) for c, x in O["no_t1_pre"].items()})

# ---- 再下一日（议息后第二个 A 股交易日，T+2）
pos = {d: R.index.get_loc(d) for d in R.index}
E["cn2"] = E.cn.map(lambda d: R.index[pos[d] + 1] if pos[d] + 1 < len(R.index) else pd.NaT)
E = E[E.cn2.notna()]
EM2 = E[E.cn >= MAIN]; ER2 = E[E.cn < MAIN]
DELIV = FUT
O["d2"] = grp(EM2, MAIN, END, col="cn2"); O["d2_ref"] = grp(ER2, REF0, MAIN, col="cn2")
O["d2_gap"] = grp(EM2, MAIN, END, GAP, col="cn2"); O["d2_in"] = grp(EM2, MAIN, END, IN, col="cn2")
O["d2_act"] = {a: grp(EM2[EM2.act == a], MAIN, END, col="cn2") for a in ["加息", "降息", "不变"]}
O["d2_spx"] = {k: grp(EM2[fn(EM2.spx)], MAIN, END, col="cn2") for k, fn in [("美股跌", lambda s: s < 0), ("美股涨", lambda s: s >= 0)]}
O["d2_state"] = {s: grp(EM2[EM2.state == s], MAIN, END, col="cn2") for s in ["上行", "震荡", "下行"]}
# 次日跌了 vs 次日涨了 → 再下一日
O["d2_after"] = {k: grp(EM2[fn(EM2.sh000001)], MAIN, END, col="cn2") for k, fn in [("次日跌", lambda s: s < 0), ("次日涨", lambda s: s >= 0)]}
c2 = pd.DatetimeIndex(EM2.cn2); b2 = ALL[ALL >= MAIN].difference(SHOCK)
O["d2_n_deliv"] = int(len(c2.intersection(DELIV)))
cx2 = c2.difference(DELIV).difference(T1); bx2 = b2.difference(c2).difference(DELIV).difference(T1)
O["d2_nodeliv"] = {c: cmp(R.loc[cx2, c], R.loc[bx2, c]) for c in N}; O["d2_nodeliv"]["breadth"] = bst(cx2, bx2)
O["d2_wd"] = pd.Series(c2.weekday).value_counts().to_dict()
fri = b2[b2.weekday == 4].difference(c2)
O["d2_vs_fri"] = {c: cmp(R.loc[c2[c2.weekday == 4], c], R.loc[fri, c]) for c in N}; O["d2_n_fri"] = int((c2.weekday == 4).sum())
O["d2_year"] = {}
for y in range(2015, 2027):
    e = E[E.cn2.dt.year == y]
    if len(e):
        O["d2_year"][y] = {"n": int(len(e)), **{c: round(float(e.cn2.map(R[c]).mean()), 3) for c in N}, "up": round(float((e.cn2.map(R["sh000001"]) > 0).mean() * 100))}
m2 = dict(zip(E.cn.astype(str).str[:10], E.cn2))
for e in O["events"]:
    d = m2.get(e["cn"])
    e["cn2"] = None if d is None else str(d.date())
    for c in N:
        e[c + "_2"] = None if d is None or pd.isna(R[c].get(d)) else round(float(R[c][d]), 2)
    e["ratio2"] = None if d is None or d not in br.index else round(float(br.ratio[d]), 1)
    e["deliv2"] = d is not None and d in DELIV
json.dump(O, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
pr("D2", O["d2"]); pr("D2_REF", O["d2_ref"]); pr("D2_GAP", O["d2_gap"]); pr("D2_IN", O["d2_in"])
for k in ["d2_act", "d2_spx", "d2_state", "d2_after"]:
    for a, v in O[k].items(): pr(k + ":" + a, v)
print("DELIV", O["d2_n_deliv"], O["d2_wd"]); pr("NODELIV", O["d2_nodeliv"]); print("FRI", O["d2_n_fri"], {c: (x["mean"], x["up"], x["b_up"], x["p"]) for c, x in O["d2_vs_fri"].items()})
print(O["d2_year"])

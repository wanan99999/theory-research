# 星期效应研究：周一到周五的三大指数涨跌、上涨家数占比；跳空 vs 盘中；行情状态；分年；排除节假日、交割日前一天。
# 数据复用交割日研究缓存（三大指数日线含开盘价、全 A 涨跌家数、交割日表）。输出 results.json
import os, json, pickle, sys
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(os.path.dirname(HERE), "delivery-day", "cache")
idx = pickle.load(open(os.path.join(C, "idx.pkl"), "rb"))
br = pickle.load(open(os.path.join(C, "breadth.pkl"), "rb"))
br["ratio"] = br["up"] / (br["up"] + br["down"]) * 100
dd = pickle.load(open(os.path.join(C, "days.pkl"), "rb"))
N = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
CL = pd.DataFrame({c: idx[c]["close"] for c in N}); OP = pd.DataFrame({c: idx[c]["open"] for c in N})
R = CL.pct_change() * 100                                  # 全天
GAP = (OP / CL.shift() - 1) * 100                          # 跳空：昨收 → 今开
IN = (CL / OP - 1) * 100                                   # 盘中：今开 → 今收
ALL = R.index
MAIN = pd.Timestamp("2023-01-01")
SHOCK = ALL[(ALL >= "2024-09-24") & (ALL <= "2024-10-14")]
WD = ["周一", "周二", "周三", "周四", "周五"]

# 节前最后一天、节后第一天（相邻交易日之间有工作日休市）
hol = []
for i in range(1, len(ALL)):
    if len(pd.bdate_range(ALL[i - 1] + pd.Timedelta(days=1), ALL[i] - pd.Timedelta(days=1))):
        hol += [ALL[i - 1], ALL[i]]
HOL = pd.DatetimeIndex(sorted(set(hol)))
FUT = pd.DatetimeIndex(dd[dd.kind == "fut"].date)
T1 = pd.DatetimeIndex([ALL[ALL.get_loc(d) - 1] for d in FUT if d in ALL])     # 交割日前一天

# 行情状态：上证收盘 vs 60 日均线及均线方向（前一天收盘时的状态）
sh = CL["sh000001"]; ma = sh.rolling(60).mean(); sl = ma / ma.shift(20) - 1
ST = pd.Series(np.select([(sh > ma) & (sl > 0), (sh < ma) & (sl < 0)], ["上行", "下行"], "震荡"), index=ALL).shift()


def days(lo, hi, excl=()):
    d = ALL[(ALL >= lo) & (ALL < hi)]
    d = d[1:] if d[0] == ALL[0] else d
    for x in excl:
        d = d.difference(x)
    return d


def cmp(a, b):
    a, b = pd.Series(a).dropna(), pd.Series(b).dropna()
    if len(a) < 5:
        return None
    return {"n": int(len(a)), "mean": round(a.mean(), 3), "med": round(a.median(), 3), "up": round((a > 0).mean() * 100, 1),
            "big": round((a <= -1).mean() * 100, 1), "b_mean": round(b.mean(), 3), "b_up": round((b > 0).mean() * 100, 1),
            "b_big": round((b <= -1).mean() * 100, 1), "p": round(float(stats.mannwhitneyu(a, b).pvalue), 3)}


def bstat(a, b):
    x, y = br.reindex(a).dropna(), br.reindex(b).dropna()
    if len(x) < 5:
        return None
    return {"n": int(len(x)), "ratio": round(x.ratio.mean(), 1), "weak": round((x.down > x.up).mean() * 100, 1),
            "up": int(round(x.up.mean())), "down": int(round(x.down.mean())), "b_ratio": round(y.ratio.mean(), 1),
            "p": round(float(stats.mannwhitneyu(x.ratio, y.ratio).pvalue), 3)}


def by_wd(D, S=R):
    out = {}
    for w in range(5):
        a = D[D.weekday == w]; b = D[D.weekday != w]
        out[WD[w]] = {"idx": {c: cmp(S.loc[a, c], S.loc[b, c]) for c in N}, "breadth": bstat(a, b)}
    kw = {c: round(float(stats.kruskal(*[S.loc[D[D.weekday == w], c].dropna() for w in range(5)]).pvalue), 3) for c in N}
    return out, kw


END = pd.Timestamp("2099-01-01")
O = {"asof": str(ALL[-1].date())}
DM = days(MAIN, END, [SHOCK]); DR = days(pd.Timestamp("2015-01-01"), MAIN)
O["main"], O["kw"] = by_wd(DM)
O["ref"], O["kw_ref"] = by_wd(DR)
O["all_main"] = {c: round(R.loc[DM, c].mean(), 3) for c in N} | {c + "_up": round((R.loc[DM, c] > 0).mean() * 100, 1) for c in N} | {"ratio": round(br.reindex(DM).ratio.mean(), 1)}
O["gap"], _ = by_wd(DM, GAP); O["intra"], _ = by_wd(DM, IN)
O["state"] = {}
for s_ in ["上行", "震荡", "下行"]:
    D = DM[ST.reindex(DM) == s_]
    O["state"][s_] = {"n": int(len(D)), **{WD[w]: {c: cmp(R.loc[D[D.weekday == w], c], R.loc[D[D.weekday != w], c]) for c in N} for w in range(5)}}
O["year"] = {}
for y in range(2015, 2027):
    D = ALL[(ALL.year == y)].difference(SHOCK)
    O["year"][y] = {WD[w]: {c: round(R.loc[D[D.weekday == w], c].mean(), 3) for c in N} | {"up": round((R.loc[D[D.weekday == w], "sh000001"] > 0).mean() * 100)} for w in range(5)}
DX = days(MAIN, END, [SHOCK, HOL, T1])
O["excl"], O["kw_excl"] = by_wd(DX)
O["excl_n"] = {"hol": int(len(HOL[(HOL >= MAIN)])), "t1": int(len(T1[T1 >= MAIN]))}
O["shock_incl"], _ = by_wd(days(MAIN, END))
json.dump(O, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)

if "-q" in sys.argv:
    sys.exit()
def pr(t, o):
    for w in WD:
        v = o[w]; b = v.get("breadth")
        print(t, w, {N[c][:2]: (x["n"], x["mean"], x["up"], x["big"], "|", x["b_mean"], x["b_up"], "p", x["p"]) for c, x in v["idx"].items() if x}, "BR", (b["ratio"], b["b_ratio"], b["weak"], b["p"]) if b else None)
pr("MAIN", O["main"]); print("kw", O["kw"])
pr("REF", O["ref"]); print("kw_ref", O["kw_ref"])
pr("GAP", O["gap"]); pr("IN", O["intra"])
for s_, v in O["state"].items():
    print(s_, v["n"], {w: {N[c][:2]: (x["n"], x["mean"], x["up"], x["p"]) for c, x in v[w].items() if x} for w in WD})
print("year", {y: {w: (v[w]["sh000001"], v[w]["sz399006"]) for w in WD} for y, v in O["year"].items()})
pr("EXCL", O["excl"]); print("kw_excl", O["kw_excl"], O["excl_n"])
pr("SHOCKIN", O["shock_incl"])

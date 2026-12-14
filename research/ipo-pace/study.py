# 新股密集发行 / IPO 提速会压制大盘吗 → results.json
# 口径：沪深两市新股（不含北交所），按申购日归周；募资额缺失时用 发行股数×发行价
import os, json, pickle
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(os.path.dirname(HERE), "delivery-day", "cache")
idx = pickle.load(open(os.path.join(C, "idx.pkl"), "rb"))
br = pickle.load(open(os.path.join(C, "breadth.pkl"), "rb"))
br["ratio"] = br["up"] / (br["up"] + br["down"]) * 100
N = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
CL = pd.DataFrame({c: idx[c]["close"] for c in N})
ASOF = str(CL.index[-1].date())
MAIN, START = pd.Timestamp("2023-01-01"), pd.Timestamp("2015-01-01")

ipo = pickle.load(open(os.path.join(HERE, "cache", "ipo.pkl"), "rb"))
ipo = ipo[(ipo.APPLY_DATE >= "2014-01-01") & (ipo.APPLY_DATE <= CL.index[-1])].copy()
ipo["bj"] = ipo.SECURITY_CODE.str[0].isin(["4", "8", "9"])
ipo["amt"] = ipo.TOTAL_RAISE_FUNDS.fillna(ipo.ISSUE_NUM * ipo.ISSUE_PRICE / 1e4)
ipo["board"] = np.where(ipo.SECURITY_CODE.str.startswith("688"), "kc", np.where(ipo.SECURITY_CODE.str[:3].isin(["300", "301"]), "cy", "main"))
I = ipo[~ipo.bj]

# ---------- 周度 ----------
WK = CL.resample("W-FRI").last().dropna(how="all")
WR = WK.pct_change() * 100
WB = br.ratio.resample("W-FRI").mean()
wk = I.groupby(pd.Grouper(key="APPLY_DATE", freq="W-FRI")).agg(n=("amt", "size"), amt=("amt", "sum"), big=("amt", "max"))
wk = wk.reindex(WK.index).fillna(0)
for b in ["kc", "cy"]:
    wk["amt_" + b] = I[I.board == b].groupby(pd.Grouper(key="APPLY_DATE", freq="W-FRI")).amt.sum().reindex(WK.index).fillna(0)
# 提速：最近 4 周募资 vs 之前 26 周的周均（×4）
wk["acc"] = wk.amt.rolling(4).sum() / (wk.amt.shift(4).rolling(26).mean() * 4)
wk["accn"] = wk.n.rolling(4).sum() / (wk.n.shift(4).rolling(26).mean() * 4)


def wcmp(sel, base, lag):
    """lag=0 当周；lag=1 下一周"""
    out = {}
    for c in N:
        r = WR[c].shift(-lag)
        a, b = r.reindex(sel).dropna(), r.reindex(base).dropna()
        out[c] = None if len(a) < 5 or len(b) < 5 else {"n": int(len(a)), "mean": round(a.mean(), 3), "up": round((a > 0).mean() * 100, 1),
                                                        "b_mean": round(b.mean(), 3), "b_up": round((b > 0).mean() * 100, 1),
                                                        "p": round(float(stats.mannwhitneyu(a, b).pvalue), 4)}
    r = WB.shift(-lag); a, b = r.reindex(sel).dropna(), r.reindex(base).dropna()
    out["breadth"] = None if len(a) < 5 else {"ratio": round(a.mean(), 1), "b_ratio": round(b.mean(), 1), "p": round(float(stats.mannwhitneyu(a, b).pvalue), 4)}
    return out


def terc(col, lo, hi):
    W = wk[(wk.index >= lo) & (wk.index < hi)]
    W = W[W[col].notna()]
    q1, q2 = W[col].quantile([1 / 3, 2 / 3])
    g = {"低": W.index[W[col] <= q1], "中": W.index[(W[col] > q1) & (W[col] <= q2)], "高": W.index[W[col] > q2]}
    out = {"q": [round(q1, 2), round(q2, 2)], "groups": {}}
    for k, s in g.items():
        out["groups"][k] = {"n": int(len(s)), "avg": round(float(W.loc[s, col].mean()), 2), "avg_amt": round(float(W.loc[s, "amt"].mean()), 1),
                            **{lag: {c: (round(WR[c].shift(-l).reindex(s).mean(), 3), round((WR[c].shift(-l).reindex(s).dropna() > 0).mean() * 100, 1))
                                     for c in N} for lag, l in [("same", 0), ("next", 1)]}}
    out["hi_vs_lo"] = {lag: wcmp(g["高"], g["低"], l) for lag, l in [("same", 0), ("next", 1)]}
    out["hi_vs_rest"] = {lag: wcmp(g["高"], g["低"].append(g["中"]) if hasattr(g["低"], "append") else g["低"].union(g["中"]), l) for lag, l in [("same", 0), ("next", 1)]}
    return out


res = {"asof": ASOF, "periods": {}}
for pk, (lo, hi) in {"main": (MAIN, pd.Timestamp("2099-01-01")), "ref": (START, MAIN)}.items():
    r = {}
    W = wk[(wk.index >= lo) & (wk.index < hi)]
    r["weeks"] = int(len(W)); r["ipo_n"] = int(W.n.sum()); r["ipo_amt"] = round(float(W.amt.sum()), 1)
    r["amt"] = terc("amt", lo, hi)        # 募资额高低
    r["acc"] = terc("acc", lo, hi)        # 提速（相对过去半年）
    r["corr"] = {c: {"same": round(float(stats.spearmanr(W.amt, WR[c].reindex(W.index), nan_policy="omit")[0]), 3),
                     "next": round(float(stats.spearmanr(W.amt, WR[c].shift(-1).reindex(W.index), nan_policy="omit")[0]), 3),
                     "p_next": round(float(stats.spearmanr(W.amt, WR[c].shift(-1).reindex(W.index), nan_policy="omit")[1]), 4)} for c in N}
    # 分板块：科创板募资 → 科创综指；创业板募资 → 创业板指
    r["board"] = {}
    for b, c in [("kc", "sh000680"), ("cy", "sz399006")]:
        x = W["amt_" + b]; pos = W.index[x > x[x > 0].median()] if (x > 0).sum() > 10 else W.index[:0]
        rest = W.index.difference(pos)
        r["board"][b] = {"thr": round(float(x[x > 0].median()), 1), "same": wcmp(pos, rest, 0)[c], "next": wcmp(pos, rest, 1)[c]}
    # 大单新股（单只募资 ≥ 30 亿）当周/下周
    bigw = W.index[W.big >= 30]
    r["big"] = {"n": int(len(bigw)), "same": wcmp(bigw, W.index.difference(bigw), 0), "next": wcmp(bigw, W.index.difference(bigw), 1)}
    res["periods"][pk] = r

# ---------- 月度 + 反向：先跌后放缓 ----------
MC = CL.resample("ME").last(); MR = MC.pct_change() * 100
mo = I.groupby(pd.Grouper(key="APPLY_DATE", freq="ME")).agg(n=("amt", "size"), amt=("amt", "sum")).reindex(MC.index).fillna(0)
M = mo[(mo.index >= START)]
res["monthly"] = [{"m": d.strftime("%Y-%m"), "n": int(M.n[d]), "amt": round(float(M.amt[d]), 1), "sh": None if pd.isna(MR.sh000001[d]) else round(MR.sh000001[d], 2)} for d in M.index]
past3 = (MC.sh000001 / MC.sh000001.shift(3) - 1) * 100
rev = {}
for pk, (lo, hi) in {"main": (MAIN, pd.Timestamp("2099-01-01")), "ref": (START, MAIN), "all": (START, pd.Timestamp("2099-01-01"))}.items():
    s = M[(M.index >= lo) & (M.index < hi)].index
    fwd = stats.spearmanr(M.amt.reindex(s), MR.sh000001.shift(-1).reindex(s), nan_policy="omit")
    same = stats.spearmanr(M.amt.reindex(s), MR.sh000001.reindex(s), nan_policy="omit")
    back = stats.spearmanr(past3.shift(1).reindex(s), M.amt.reindex(s), nan_policy="omit")   # 过去 3 个月涨跌 → 本月发行
    rev[pk] = {"n": int(len(s)), "same": [round(float(same[0]), 3), round(float(same[1]), 4)], "fwd": [round(float(fwd[0]), 3), round(float(fwd[1]), 4)],
               "back": [round(float(back[0]), 3), round(float(back[1]), 4)]}
res["reverse"] = rev
# 过去 3 个月上证涨跌分组 → 本月新股募资
s = M.index[past3.shift(1).reindex(M.index).notna()]
p3 = past3.shift(1).reindex(s)
grp = pd.cut(p3, [-99, -10, -3, 3, 10, 99], labels=["跌超10%", "跌3~10%", "±3%内", "涨3~10%", "涨超10%"])
res["back_groups"] = {str(g): {"n": int((grp == g).sum()), "amt": round(float(M.amt.reindex(s)[grp == g].mean()), 1),
                               "cnt": round(float(M.n.reindex(s)[grp == g].mean()), 1)} for g in grp.cat.categories}
res["yearly"] = {int(y): {"n": int(g.n.sum()), "amt": round(float(g.amt.sum()), 1)} for y, g in mo[mo.index >= START].groupby(mo[mo.index >= START].index.year)}
# 创业板：分年看「创业板新股募资多的周」下一周创业板指；去掉年份差异后再检验
W = wk[wk.index >= MAIN]; x = W.amt_cy; pos = W.index[x > x[x > 0].median()]
nx = WR.sz399006.shift(-1)
res["cy_years"] = {int(y): {"n": int(len(W.index[W.index.year == y].intersection(pos))), "hi": round(float(nx.reindex(W.index[W.index.year == y].intersection(pos)).mean()), 2),
                            "rest_n": int(len(W.index[W.index.year == y].difference(pos))), "rest": round(float(nx.reindex(W.index[W.index.year == y].difference(pos)).mean()), 2)}
                   for y in sorted(set(W.index.year))}
dm = nx.reindex(W.index) - nx.reindex(W.index).groupby(W.index.year).transform("mean")
res["cy_demean_p"] = round(float(stats.mannwhitneyu(dm.reindex(pos).dropna(), dm.drop(pos).dropna()).pvalue), 3)
json.dump(res, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)

m = res["periods"]["main"]
print("main weeks", m["weeks"], m["ipo_n"], m["ipo_amt"])
for k in ["amt", "acc"]:
    print(k, m[k]["q"]); [print(" ", g, v) for g, v in m[k]["groups"].items()]
    print("  hi_vs_lo", json.dumps(m[k]["hi_vs_lo"], ensure_ascii=False, default=float))
print("corr", m["corr"]); print("board", m["board"]); print("big", m["big"]["n"], m["big"]["same"]["sh000001"], m["big"]["next"]["sh000001"])
r = res["periods"]["ref"]
for k in ["amt", "acc"]:
    print("REF", k); [print(" ", g, v) for g, v in r[k]["groups"].items()]; print("  ", json.dumps(r[k]["hi_vs_lo"]["next"], ensure_ascii=False, default=float))
print("REF corr", r["corr"]); print("REF board", r["board"])
print("reverse", rev); print("back_groups", res["back_groups"]); print("yearly", res["yearly"])

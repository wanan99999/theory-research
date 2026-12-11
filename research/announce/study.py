"""增持/回购/减持公告事件研究 → results.json"""
import pandas as pd, numpy as np, json, os
from scipy import stats
import evlib as E

M = E.Market()
ev = pd.read_pickle(os.path.join(E.CACHE, "events.pkl"))
IDX = pd.read_pickle(r"D:\theory-research\research\fomc\cache\idx.pkl")["sh000001"]["close"]
ma60 = IDX.rolling(60).mean()
state = ((IDX > ma60) & (ma60 > ma60.shift(20))).map({True: "上涨趋势", False: "非上涨趋势"})
O = -E.W[0]                     # 反应日在窗口中的位置
TWO = {"增持计划", "回购预案", "减持计划", "增持结果", "减持结果"}
TYPES = ["增持计划", "回购预案", "减持计划", "增持结果", "减持结果"]

rows = []
for i, x in ev.iterrows():
    t0 = M.t0(x.date)
    p = M.path(x.col, t0)
    if not p or t0 >= len(M.dates): continue
    ar = p["ar"]
    if not np.isfinite(ar[O]): continue                 # 反应日停牌的剔除
    two = x.col.startswith("sz30") and x.type in TWO    # 创业板：巨潮日期比实际反应早，公告当天 = 公告日 + 下一个交易日
    gap0 = p["ag0"]
    if two:
        ar = np.concatenate([ar[:O], [np.nansum(ar[O:O + 2])], ar[O + 2:]])
        gap0 = np.nansum([p["ag0"], p["ag1"]])
    ar = ar[:O + 61]                                    # 统一为反应日前 10 天 ~ 后 60 天
    d_prev = M.dates[t0 - 1]
    st = state.get(d_prev, np.nan)
    end = len(M.dates) - 1 - t0 - (1 if two else 0)      # 反应日之后数据还有几天；窗口没走完的不算
    cs = lambda a, b: float(np.nansum(ar[O + a:O + b + 1])) * 100 if b <= end and np.isfinite(ar[O + a:O + b + 1]).any() else np.nan
    rows.append(dict(i=i, type=x.type, col=x.col, name=x["name"], date=M.dates[t0].strftime("%Y-%m-%d"), who=x.who,
                     pct=x.get("pct", np.nan), bk=p["bk"], mv=p["mv"], st=st,
                     d0=ar[O] * 100, gap=gap0 * 100, d1=cs(1, 1),
                     p5=cs(1, 5), p20=cs(1, 20), p60=cs(1, 60) if O + 60 < len(ar) and np.isfinite(ar[O + 60]) else np.nan,
                     pre10=cs(-10, -1), pre20=p["pre20"] * 100, raw0=p["raw"][O] * 100,
                     path=[None if not np.isfinite(v) else round(float(v) * 100, 4) for v in ar]))
D = pd.DataFrame(rows)
D["yr"] = D.date.str[:4]
D.drop(columns="path").to_pickle(os.path.join(E.CACHE, "D.pkl"))


def st_(s):
    s = pd.Series(s).dropna()
    if len(s) < 5: return None
    t = stats.ttest_1samp(s, 0)
    return dict(n=int(len(s)), mean=round(float(s.mean()), 3), med=round(float(s.median()), 3),
                up=round(float((s > 0).mean() * 100), 1), p=round(float(t.pvalue), 4))


def cmp(a, b):
    a, b = pd.Series(a).dropna(), pd.Series(b).dropna()
    if len(a) < 5 or len(b) < 5: return None
    return round(float(stats.mannwhitneyu(a, b).pvalue), 4)


MET = ["d0", "gap", "p5", "p20", "p60", "pre10"]


def block(x):
    return {m: st_(x[m]) for m in MET}


R = dict(asof=M.dates[-1].strftime("%Y-%m-%d"), start="2023-01-01", buckets=E.BNAMES,
         bdef=[[b[0], b[1], b[2]] for b in E.BUCKETS])
R["all"] = {t: block(D[D.type == t]) for t in TYPES}
R["bk"] = {t: [block(D[(D.type == t) & (D.bk == k)]) for k in range(4)] for t in TYPES}
R["bk_p"] = {t: {m: cmp(D[(D.type == t) & (D.bk == 0)][m], D[(D.type == t) & (D.bk == 3)][m]) for m in MET} for t in TYPES}
# 平均路径（反应日前 10 天 ~ 后 60 天，累计超额）
P = {}
for t in TYPES:
    P[t] = []
    for k in range(4):
        idx = D[(D.type == t) & (D.bk == k)].index
        A = np.array([rows[j]["path"] for j in idx], dtype=float)
        m = np.nanmean(A, 0); P[t].append([round(v, 3) for v in np.nancumsum(m) - np.nancumsum(m)[O - 1]])
R["path"] = P
R["who"] = {t: {w: [block(D[(D.type == t) & (D.who == w) & (D.bk == k)]) for k in range(4)] + [block(D[(D.type == t) & (D.who == w)])]
                for w in ["大股东", "董监高", "其他股东"]} for t in ["增持计划", "减持计划"]}
R["state"] = {t: {s: [block(D[(D.type == t) & (D.st == s) & (D.bk == k)]) for k in range(4)] + [block(D[(D.type == t) & (D.st == s)])]
                  for s in ["上涨趋势", "非上涨趋势"]} for t in TYPES}
R["yr"] = {t: {y: block(D[(D.type == t) & (D.yr == y)]) for y in ["2023", "2024", "2025", "2026"]} for t in TYPES}
# 公告前走势：前 20 日超额跌超 10% / 其他
R["pre"] = {}
for t in TYPES:
    x = D[D.type == t]
    R["pre"][t] = {"前20日跌超10%": block(x[x.pre20 < -10]), "前20日-10%~+10%": block(x[(x.pre20 >= -10) & (x.pre20 <= 10)]),
                   "前20日涨超10%": block(x[x.pre20 > 10])}
# 规模（占总股本比例）三等分
R["size"] = {}
for t in ["回购预案", "增持结果", "减持结果"]:
    x = D[(D.type == t) & D.pct.notna()]
    if len(x) < 30: continue
    q = x.pct.quantile([1 / 3, 2 / 3]).values
    R["size"][t] = dict(cut=[round(float(v), 3) for v in q],
                        g=[block(x[x.pct <= q[0]]), block(x[(x.pct > q[0]) & (x.pct <= q[1])]), block(x[x.pct > q[1]])])
R["n"] = {t: int((D.type == t).sum()) for t in TYPES}
R["n_bk"] = {t: [int(((D.type == t) & (D.bk == k)).sum()) for k in range(4)] for t in TYPES}
# 最近事件明细（核心表）
rec = D[D.type.isin(["增持计划", "回购预案", "减持计划"])].sort_values("date", ascending=False).head(300)
R["recent"] = [dict(date=r.date, name=r["name"], code=r.col[2:], type=r.type, who=r.who, bk=E.BNAMES[r.bk], mv=round(r.mv, 0),
                    d0=round(r.d0, 2), p5=None if pd.isna(r.p5) else round(r.p5, 2), p20=None if pd.isna(r.p20) else round(r.p20, 2))
               for _, r in rec.iterrows()]
json.dump(R, open(os.path.join(E.HERE, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)

for t in TYPES:
    print("==", t, R["n"][t])
    for k in range(4):
        b = R["bk"][t][k]
        print("  %s n=%d d0 %+.2f(%.0f%%) gap %+.2f p5 %+.2f(p%.3f) p20 %+.2f(p%.3f,%.0f%%) p60 %s pre10 %+.2f" % (
            E.BNAMES[k], b["d0"]["n"], b["d0"]["mean"], b["d0"]["up"], b["gap"]["mean"], b["p5"]["mean"], b["p5"]["p"], b["p20"]["mean"], b["p20"]["p"], b["p20"]["up"],
            "%+.2f(p%.3f)" % (b["p60"]["mean"], b["p60"]["p"]) if b["p60"] else "-", b["pre10"]["mean"]))
    print("  大vs微 p:", R["bk_p"][t])

# 平时基准：2023 年以来所有股票-交易日（同一市值组）的超额涨跌分布
def roll(a, n):
    c = np.nancumsum(np.nan_to_num(a), axis=0)
    out = np.full_like(a, np.nan)
    out[n:] = c[n:] - c[:-n]
    return out
A = M.ar * 100
s0 = int(np.searchsorted(M.dates.values, np.datetime64("2023-01-01")))
f5 = np.roll(roll(A, 5), -5, axis=0); f20 = np.roll(roll(A, 20), -20, axis=0)     # t+1..t+5 / t+1..t+20
base = []
rng = np.random.default_rng(0)
for k in range(4):
    out = {}
    for nm, X in [("d0", A), ("p5", f5), ("p20", f20)]:
        m = (M.bk[s0:-21] == k) & np.isfinite(A[s0:-21])
        v = X[s0:-21][m]; v = v[np.isfinite(v)]
        v = rng.choice(v, min(len(v), 300000), replace=False)
        out[nm] = dict(mean=round(float(v.mean()), 3), med=round(float(np.median(v)), 3), up=round(float((v > 0).mean() * 100), 1))
    base.append(out)
R["base"] = base
json.dump(R, open(os.path.join(E.HERE, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
for k in range(4): print(E.BNAMES[k], base[k])

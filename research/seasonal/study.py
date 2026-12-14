# 季节性说法：五穷六绝七翻身、春季躁动、两会行情 → results.json
# 数据复用交割日研究的缓存（三大指数日线、全 A 涨跌家数）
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
R = CL.pct_change() * 100
ALL = R.index
START, MAIN = pd.Timestamp("2015-01-01"), pd.Timestamp("2023-01-01")
LAST = ALL[-1]
ASOF = str(LAST.date())
SHOCK = ALL[(ALL >= "2024-09-24") & (ALL <= "2024-10-14")]       # 9·24 政策冲击，不进「平时」
rng = np.random.default_rng(7)
PER = {"main": (MAIN, pd.Timestamp("2099-01-01")), "ref": (START, MAIN)}


def daycmp(ev, base):
    out = {}
    for c in N:
        a, b = R.loc[ev, c].dropna(), R.loc[base, c].dropna()
        if len(a) < 5:
            out[c] = None; continue
        out[c] = {"n": int(len(a)), "mean": round(a.mean(), 3), "up": round((a > 0).mean() * 100, 1), "b_mean": round(b.mean(), 3),
                  "b_up": round((b > 0).mean() * 100, 1), "p": round(float(stats.mannwhitneyu(a, b).pvalue), 3)}
    a, b = br.reindex(ev).dropna(), br.reindex(base).dropna()
    out["breadth"] = None if len(a) < 5 else {"n": int(len(a)), "ratio": round(a.ratio.mean(), 1), "b_ratio": round(b.ratio.mean(), 1),
                                               "weak": round((a.down > a.up).mean() * 100, 1), "b_weak": round((b.down > b.up).mean() * 100, 1),
                                               "p": round(float(stats.mannwhitneyu(a.ratio, b.ratio).pvalue), 3)}
    return out


def boot(vals, pool, n=4000):
    """k 个事件窗口的平均 vs 从 pool（同长度任意窗口）随机抽 k 个的平均；双侧 p"""
    vals = [v for v in vals if np.isfinite(v)]; pool = np.asarray([p for p in pool if np.isfinite(p)])
    if len(vals) < 2 or len(pool) < 20:
        return None
    m = np.mean(vals)
    sims = rng.choice(pool, size=(n, len(vals))).mean(axis=1)
    p = 2 * min((sims <= m).mean(), (sims >= m).mean())
    return {"k": len(vals), "mean": round(float(m), 2), "up": round(float(np.mean(np.array(vals) > 0) * 100)), "b_mean": round(float(pool.mean()), 2),
            "b_up": round(float((pool > 0).mean() * 100)), "p": round(float(min(p, 1)), 3)}


def win_ret(c, i0, i1):
    """从第 i0 个交易日收盘到第 i1 个交易日收盘的涨跌（%）"""
    if i0 < 0 or i1 >= len(ALL) or i1 <= i0:
        return np.nan
    a, b = CL[c].iloc[i0], CL[c].iloc[i1]
    return float((b / a - 1) * 100) if pd.notna(a) and pd.notna(b) else np.nan


def pool(c, n, lo, hi):
    """lo~hi 期间所有 n 个交易日窗口的涨跌（窗口不碰 9·24 冲击期）"""
    s = (CL[c] / CL[c].shift(n) - 1) * 100
    pos = np.arange(len(ALL))
    ok = (ALL >= lo) & (ALL < hi)
    sh = np.zeros(len(ALL), bool); sh[ALL.isin(SHOCK)] = True
    hit = pd.Series(sh).rolling(n + 1, min_periods=1).max().values.astype(bool)
    return s[ok & ~hit].dropna().values


def win_breadth(i0, i1):
    d = ALL[i0 + 1:i1 + 1]
    x = br.reindex(d).dropna()
    return round(x.ratio.mean(), 1) if len(x) else None


out = {"asof": ASOF}

# ================= 一、月度涨跌（五穷六绝七翻身、春季躁动共用） =================
me = CL[CL.index >= "2014-12-01"].groupby(CL.index[CL.index >= "2014-12-01"].to_period("M")).tail(1)
mr = (me / me.shift() - 1) * 100
mr.index = me.index.to_period("M")
last_full = (LAST + pd.Timedelta(days=1)).to_period("M") if (LAST + pd.Timedelta(days=1)).month != LAST.month else LAST.to_period("M") - 1
mr = mr[(mr.index >= pd.Period("2015-01", "M")) & (mr.index <= last_full)]
out["monthly"] = {str(p): {c: (None if pd.isna(mr.loc[p, c]) else round(float(mr.loc[p, c]), 2)) for c in N} for p in mr.index}
mb = {}
for k, (lo, hi) in PER.items():
    x = mr[(mr.index.start_time >= lo) & (mr.index.start_time < hi)]
    mb[k] = {}
    for m in range(1, 13):
        y = x[x.index.month == m]
        mb[k][m] = {c: {"n": int(y[c].notna().sum()), "mean": round(float(y[c].mean()), 2) if y[c].notna().any() else None,
                        "up": int((y[c] > 0).sum()), "med": round(float(y[c].median()), 2) if y[c].notna().any() else None} for c in N}
out["month_stat"] = mb

# 按交易日比较：某月的每天 vs 其余月份的每天（2023 起主结论）
dd = {}
for k, (lo, hi) in PER.items():
    days = ALL[(ALL >= lo) & (ALL < hi) & (ALL <= last_full.end_time)]
    dd[k] = {}
    for m in range(1, 13):
        ev = days[(days.month == m)].difference(SHOCK)
        base = days[days.month != m].difference(SHOCK)
        dd[k][m] = daycmp(ev, base)
    for lab, ms in (("5-6月", (5, 6)), ("1-3月", (1, 2, 3))):
        ev = days[days.month.isin(ms)].difference(SHOCK); base = days[~days.month.isin(ms)].difference(SHOCK)
        dd[k][lab] = daycmp(ev, base)
out["month_day"] = dd

# 七翻身：6 月跌了之后 7 月是否反弹
seven = []
for y in range(2015, last_full.year + 1):
    p6, p7 = pd.Period(f"{y}-06", "M"), pd.Period(f"{y}-07", "M")
    if p7 in mr.index:
        seven.append({"y": y, **{f"jun_{c}": round(float(mr.loc[p6, c]), 2) if pd.notna(mr.loc[p6, c]) else None for c in N},
                      **{f"jul_{c}": round(float(mr.loc[p7, c]), 2) if pd.notna(mr.loc[p7, c]) else None for c in N}})
out["seven"] = seven

# 5~6 月两个月累计 vs 任意 42 个交易日左右（按实际天数）窗口
def span(y, m0, m1):
    a = ALL[(ALL.year == y) & (ALL.month == m0)]
    b = ALL[(ALL.year == y) & (ALL.month == m1)]
    if len(a) == 0 or len(b) == 0 or b[-1] > last_full.end_time:
        return None
    i0 = ALL.get_loc(a[0]) - 1; i1 = ALL.get_loc(b[-1])
    return i0, i1


def window_test(spans, lab):
    res = {}
    for k, (lo, hi) in PER.items():
        sp = [(y, s) for y, s in spans if s and lo <= ALL[s[1]] < hi]
        if not sp:
            continue
        n = int(round(np.mean([s[1] - s[0] for _, s in sp])))
        res[k] = {"days": n, "years": [y for y, _ in sp]}
        for c in N:
            vals = [win_ret(c, *s) for _, s in sp]
            res[k][c] = boot(vals, pool(c, n, lo, hi))
            res[k][c + "_list"] = [None if not np.isfinite(v) else round(v, 2) for v in vals]
        res[k]["breadth_list"] = [win_breadth(*s) for _, s in sp]
    return res


out["mayjun"] = window_test([(y, span(y, 5, 6)) for y in range(2015, last_full.year + 1)], "5-6月")
out["q1"] = window_test([(y, span(y, 1, 3)) for y in range(2015, last_full.year + 1)], "1-3月")

# ================= 二、春节前后 =================
SF = []
for i in range(1, len(ALL)):
    d0, d1 = ALL[i - 1], ALL[i]
    if d1 < pd.Timestamp("2015-01-05") or (d1 - d0).days < 6:
        continue
    if (d0 + pd.Timedelta(days=1)).month in (1, 2):
        SF.append((d0, d1))
out["sf_dates"] = [[str(a.date()), str(b.date())] for a, b in SF]
sf = {}
for lab, f in (("节前10天", lambda a, b: (ALL.get_loc(a) - 10, ALL.get_loc(a))), ("节后10天", lambda a, b: (ALL.get_loc(a), ALL.get_loc(a) + 10)),
               ("节前20天", lambda a, b: (ALL.get_loc(a) - 20, ALL.get_loc(a))), ("节后20天", lambda a, b: (ALL.get_loc(a), ALL.get_loc(a) + 20))):
    sf[lab] = {}
    n = 10 if "10" in lab else 20
    for k, (lo, hi) in PER.items():
        sp = [(a.year if a.month > 1 else a.year, f(a, b)) for a, b in SF if lo <= a < hi and f(a, b)[1] < len(ALL)]
        sf[lab][k] = {"years": [y for y, _ in sp]}
        for c in N:
            vals = [win_ret(c, *s) for _, s in sp]
            sf[lab][k][c] = boot(vals, pool(c, n, lo, hi))
            sf[lab][k][c + "_list"] = [None if not np.isfinite(v) else round(v, 2) for v in vals]
        sf[lab][k]["breadth_list"] = [win_breadth(*s) for _, s in sp]
out["sf"] = sf

# ================= 三、两会 =================
# 会期：全国政协开幕 ~ 全国人大闭幕（2020 年因疫情推迟到 5 月）
LH = [("2015-03-03", "2015-03-15"), ("2016-03-03", "2016-03-16"), ("2017-03-03", "2017-03-15"), ("2018-03-03", "2018-03-20"),
      ("2019-03-03", "2019-03-15"), ("2020-05-21", "2020-05-28"), ("2021-03-04", "2021-03-11"), ("2022-03-04", "2022-03-11"),
      ("2023-03-04", "2023-03-13"), ("2024-03-04", "2024-03-11"), ("2025-03-04", "2025-03-11"), ("2026-03-04", "2026-03-12")]
rows, segs = [], {"会前10天": [], "会期": [], "会后10天": [], "会前10天到会后10天": []}
for o, e in LH:
    o, e = pd.Timestamp(o), pd.Timestamp(e)
    i_pre = ALL.searchsorted(o) - 1                      # 开幕前最后一个交易日
    i_end = ALL.searchsorted(e, side="right") - 1        # 闭幕当天或之前最后一个交易日
    sp = {"会前10天": (i_pre - 10, i_pre), "会期": (i_pre, i_end), "会后10天": (i_end, i_end + 10), "会前10天到会后10天": (i_pre - 10, i_end + 10)}
    r = {"y": o.year, "open": str(o.date()), "close": str(e.date()), "days": int(i_end - i_pre)}
    for s, (a, b) in sp.items():
        segs[s].append((o, (a, b)))
        for c in N:
            v = win_ret(c, a, b); r[f"{s}|{c}"] = None if not np.isfinite(v) else round(v, 2)
        r[f"{s}|br"] = win_breadth(a, b)
    rows.append(r)
out["lh_list"] = rows
lh = {}
for s, sp in segs.items():
    lh[s] = {}
    for k, (lo, hi) in PER.items():
        x = [(o, ab) for o, ab in sp if lo <= o < hi]
        if not x:
            continue
        n = int(round(np.mean([b - a for _, (a, b) in x])))
        lh[s][k] = {"days": n}
        for c in N:
            lh[s][k][c] = boot([win_ret(c, *ab) for _, ab in x], pool(c, n, lo, hi))
        bl = [win_breadth(*ab) for _, ab in x]; bl = [v for v in bl if v is not None]
        lh[s][k]["breadth"] = round(float(np.mean(bl)), 1) if bl else None
out["lh"] = lh
lo = MAIN
out["base_breadth"] = round(float(br.reindex(ALL[(ALL >= MAIN)].difference(SHOCK)).ratio.mean()), 1)

json.dump(out, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)

# ---- 打印摘要 ----
print("asof", ASOF, "last_full", last_full)
for k in PER:
    print("==", k)
    for m in range(1, 13):
        print(m, {N[c][:2]: (mb[k][m][c]["mean"], f'{mb[k][m][c]["up"]}/{mb[k][m][c]["n"]}') for c in N},
              "日均", {N[c][:2]: (dd[k][m][c]["mean"], dd[k][m][c]["b_mean"], dd[k][m][c]["p"]) for c in N if dd[k][m][c]}, "br", dd[k][m]["breadth"] and (dd[k][m]["breadth"]["ratio"], dd[k][m]["breadth"]["b_ratio"], dd[k][m]["breadth"]["p"]))
    for lab in ("5-6月", "1-3月"):
        print(lab, {N[c][:2]: (dd[k][lab][c]["mean"], dd[k][lab][c]["b_mean"], dd[k][lab][c]["p"]) for c in N if dd[k][lab][c]})
print("mayjun", json.dumps({k: {N[c][:2]: v[c] for c in N} for k, v in out["mayjun"].items()}, ensure_ascii=False))
print("q1", json.dumps({k: {N[c][:2]: v[c] for c in N} for k, v in out["q1"].items()}, ensure_ascii=False))
print("seven", seven)
for lab, v in sf.items():
    print("SF", lab, json.dumps({k: {N[c][:2]: x[c] for c in N} for k, x in v.items()}, ensure_ascii=False))
for s, v in lh.items():
    print("LH", s, json.dumps({k: {**{N[c][:2]: x[c] for c in N}, "br": x["breadth"], "d": x["days"]} for k, x in v.items()}, ensure_ascii=False))

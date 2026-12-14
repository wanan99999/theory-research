# 「高开超过 2% 大概率低走」→ results.json
# 个股：信号引擎全 A 缓存（2021-11 起，开高低收 + 复权因子），沪深两市、剔除开盘即涨停、上市前 10 个交易日
# 指数：上证指数、创业板指、科创综指 2015 起（research/us-overnight/cache/idx2.pkl）
import os, json, pickle
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
SM = r"D:\signal-monitor\cache"
a = pickle.load(open(os.path.join(SM, "bt", "hist.pkl"), "rb")); b = pickle.load(open(os.path.join(SM, "hist.pkl"), "rb"))
H = {k: pd.concat([a[k], b[k][b[k].index > a[k].index[-1]]]).sort_index() for k in ["open", "high", "low", "close", "fac", "outstanding_share"]}
cols = [c for c in H["close"].columns if c[2] in "036" and not c.startswith("sz2") and not c.startswith("sh9")]   # 沪深 A 股
H = {k: v[cols] for k, v in H.items()}
O, Hi, Lo, C, FAC, SH = H["open"], H["high"], H["low"], H["close"], H["fac"], H["outstanding_share"]
adjC = C / FAC; adjO = O / FAC
PCa = adjC.shift(1)
GAP = (adjO / PCa - 1) * 100
INTRA = (C / O - 1) * 100
RET = (adjC / PCa - 1) * 100
HIO = (Hi / O - 1) * 100
LIM = pd.Series([20.0 if c[2:5] in ("300", "301", "688", "689") else 10.0 for c in cols], index=cols)
rawPC = C.shift(1)
limit_px = (rawPC * (1 + LIM / 100)).round(2)
OPEN_LIMIT = (O >= limit_px - 0.0051) | ((O >= Hi - 1e-9) & (GAP.ge(4.8)) & (GAP.le(5.2)))       # 开盘即涨停（含 ST 5% 一字）
PREV_LIM = (RET.shift(1) >= LIM - 0.3) | ((RET.shift(1).ge(4.8)) & (RET.shift(1).le(5.2)) & (C.shift(1) >= Hi.shift(1) - 1e-9))
AGE = C.notna().cumsum()
VALID = O.notna() & C.notna() & PCa.notna() & (O > 0) & (AGE > 10) & ~OPEN_LIMIT
MCAP = (C * SH / 1e8).shift(1)                                                                    # 前一天流通市值（亿）
R5 = (adjC.shift(1) / adjC.shift(6) - 1) * 100
idx = pickle.load(open(os.path.join(os.path.dirname(HERE), "us-overnight", "cache", "idx2.pkl"), "rb"))
SHG = (idx["sh000001"]["open"] / idx["sh000001"]["close"].shift(1) - 1) * 100
SHOCK = (GAP.index >= "2024-09-24") & (GAP.index <= "2024-10-14")
ASOF = str(GAP.index[-1].date())


def flat(mask):
    m = mask & VALID
    v = m.values
    return pd.DataFrame({"gap": GAP.values[v], "intra": INTRA.values[v], "ret": RET.values[v], "hio": HIO.values[v]}).dropna()


def st(x):
    if len(x) == 0:
        return None
    return {"n": int(len(x)), "gap": round(x.gap.mean(), 3), "intra": round(x.intra.mean(), 3), "med": round(x.intra.median(), 3),
            "down": round((x.intra < 0).mean() * 100, 1), "up": round((x.intra > 0).mean() * 100, 1), "down2": round((x.intra <= -2).mean() * 100, 1),
            "hio": round(x.hio.mean(), 3), "ret_up": round((x.ret > 0).mean() * 100, 1)}


rowmask = lambda lo, hi: pd.DataFrame(np.repeat(((GAP.index >= lo) & (GAP.index < hi) & ~SHOCK)[:, None], len(cols), 1), index=GAP.index, columns=cols)
PER = {"main": ("2023-01-01", "2099-01-01"), "ref": ("2021-11-01", "2023-01-01")}
res = {"asof": ASOF, "stocks": {}}
BK = [(-99, -2, "低开 2% 以上"), (-2, 0, "低开 0~2%"), (0, 1, "高开 0~1%"), (1, 2, "高开 1~2%"), (2, 3, "高开 2~3%"), (3, 5, "高开 3~5%"), (5, 7, "高开 5~7%"), (7, 10, "高开 7~10%"), (10, 99, "高开 10% 以上")]
for pk, (lo, hi) in PER.items():
    P = rowmask(lo, hi)
    base = st(flat(P))
    out = {"all": base, "bucket": []}
    for l, h, lab in BK:
        out["bucket"].append({"lab": lab, **(st(flat(P & (GAP > l) & (GAP <= h))) or {"n": 0})})
    g2 = P & (GAP >= 2)
    out["ge2"] = st(flat(g2)); out["lt2up"] = st(flat(P & (GAP > 0) & (GAP < 2)))
    x2, x0 = flat(g2), flat(P & (GAP > 0) & (GAP < 2))
    out["p_ge2"] = float(stats.mannwhitneyu(x2.intra, x0.intra).pvalue) if len(x2) > 10 else None
    # 条件
    cond = {}
    for nm, m in [("主板", pd.DataFrame(np.repeat((LIM.values == 10)[None, :], len(GAP), 0), index=GAP.index, columns=cols)),
                  ("创业板 / 科创板", pd.DataFrame(np.repeat((LIM.values == 20)[None, :], len(GAP), 0), index=GAP.index, columns=cols)),
                  ("前一天涨停", PREV_LIM), ("前一天没涨停", ~PREV_LIM),
                  ("前 5 天涨超 15%", R5 > 15), ("前 5 天涨跌 ±5% 内", R5.abs() <= 5), ("前 5 天跌超 10%", R5 < -10),
                  ("流通市值 50 亿以下", MCAP < 50), ("流通市值 50~200 亿", (MCAP >= 50) & (MCAP < 200)), ("流通市值 200 亿以上", MCAP >= 200),
                  ("大盘同时高开 0.5% 以上", pd.DataFrame(np.repeat((SHG.reindex(GAP.index) >= 0.5).values[:, None], len(cols), 1), index=GAP.index, columns=cols)),
                  ("大盘低开或平开", pd.DataFrame(np.repeat((SHG.reindex(GAP.index) <= 0).values[:, None], len(cols), 1), index=GAP.index, columns=cols))]:
        cond[nm] = {"ge2": st(flat(g2 & m)), "base": st(flat(P & m & (GAP > 0) & (GAP < 2)))}
    out["cond"] = cond
    res["stocks"][pk] = out
# 行情阶段
REG = {"上升期": [("2025-04-08", "2025-11-13"), ("2026-03-24", "2026-05-13")], "震荡期": [("2024-10-11", "2025-04-07"), ("2025-11-14", "2026-03-23")],
       "下行期": [("2026-05-14", "2099-01-01")], "此前（参考）": [("2023-01-01", "2024-09-23")]}
res["stage"] = {}
for g, spans in REG.items():
    m = np.zeros(len(GAP), bool)
    for s, e in spans:
        m |= (GAP.index >= s) & (GAP.index <= e)
    P = pd.DataFrame(np.repeat((m & ~SHOCK)[:, None], len(cols), 1), index=GAP.index, columns=cols)
    res["stage"][g] = {"ge2": st(flat(P & (GAP >= 2))), "base": st(flat(P & (GAP > 0) & (GAP < 2))), "all": st(flat(P))}
# 年度
res["years"] = {}
for y in range(2022, 2027):
    P = rowmask(f"{y}-01-01", f"{y + 1}-01-01")
    res["years"][y] = {"ge2": st(flat(P & (GAP >= 2))), "base": st(flat(P & (GAP > 0) & (GAP < 2)))}

# ---------- 指数 ----------
NI = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
res["index"] = {}
for c, nm in NI.items():
    d = idx[c]; d = d[d.index >= "2015-01-01"]
    g = (d.open / d.close.shift(1) - 1) * 100; it = (d.close / d.open - 1) * 100; r = (d.close / d.close.shift(1) - 1) * 100
    shock = (d.index >= "2024-09-24") & (d.index <= "2024-10-14")
    o = {}
    for th in (1, 1.5, 2, 3):
        for pk, lo, hi in (("main", "2023-01-01", "2099-01-01"), ("ref", "2015-01-01", "2023-01-01")):
            mk = (g >= th) & (d.index >= lo) & (d.index < hi)
            for ex in (False, True):
                m2 = mk & ~shock if ex else mk
                x = it[m2]
                o[f"{th}|{pk}|{'ex' if ex else 'all'}"] = None if len(x) == 0 else {"n": int(len(x)), "intra": round(x.mean(), 3), "down": round((x < 0).mean() * 100, 1)}
    base = it[(d.index >= "2023-01-01") & ~shock]
    o["base"] = {"intra": round(base.mean(), 3), "down": round((base < 0).mean() * 100, 1)}
    o["list"] = [{"d": str(t.date()), "gap": round(g[t], 2), "intra": round(it[t], 2), "ret": round(r[t], 2), "shock": bool(shock[d.index.get_loc(t)])} for t in d.index[g >= 2]]
    res["index"][c] = o
json.dump(res, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)

S = res["stocks"]["main"]
print("ALL", S["all"]); print("GE2", S["ge2"], "LT2UP", S["lt2up"], "p", S["p_ge2"])
for b_ in S["bucket"]:
    print("  ", b_)
for k, v in S["cond"].items():
    print("COND", k, v["ge2"] and (v["ge2"]["n"], v["ge2"]["intra"], v["ge2"]["down"], v["ge2"]["down2"]), v["base"] and (v["base"]["intra"], v["base"]["down"]))
for k, v in res["stage"].items():
    print("STAGE", k, v["ge2"]["n"], v["ge2"]["intra"], v["ge2"]["down"], "| base", v["base"]["intra"], v["base"]["down"], "| all", v["all"]["down"])
for k, v in res["years"].items():
    print("YEAR", k, v["ge2"]["n"], v["ge2"]["intra"], v["ge2"]["down"], "| base", v["base"]["down"])
R_ = res["stocks"]["ref"]; print("REF GE2", R_["ge2"], "ALL", R_["all"]["down"])
for c, o in res["index"].items():
    print("IDX", c, {k: v for k, v in o.items() if k not in ("list",)})
    print("   list", [(e["d"], e["gap"], e["intra"], e["shock"]) for e in o["list"]])

# ---------- 补充：按天汇总（同一天的个股走势高度相关，按天看更稳） + 指数二项检验 ----------
m2 = (GAP >= 2) & VALID & pd.DataFrame(np.repeat(((GAP.index >= "2023-01-01") & ~SHOCK)[:, None], len(cols), 1), index=GAP.index, columns=cols)
mb = (GAP > 0) & (GAP < 2) & VALID & m2.notna()
mb = mb & pd.DataFrame(np.repeat(((GAP.index >= "2023-01-01") & ~SHOCK)[:, None], len(cols), 1), index=GAP.index, columns=cols)
day2 = INTRA.where(m2).mean(1); cnt2 = m2.sum(1); dayb = INTRA.where(mb).mean(1)
ok = cnt2 >= 5
diff = (day2 - dayb)[ok].dropna()
res["by_day"] = {"days": int(ok.sum()), "neg_days": round(float((day2[ok] < 0).mean() * 100), 1), "worse_days": round(float((diff < 0).mean() * 100), 1),
                 "avg_diff": round(float(diff.mean()), 3), "p": float(stats.wilcoxon(diff).pvalue)}
for c in NI:
    o = res["index"][c]
    for k in ("2|main|ex", "2|ref|ex"):
        e = o[k]; dn = round(e["n"] * e["down"] / 100)
        e["p"] = round(float(stats.binomtest(dn, e["n"], 0.5, alternative="greater").pvalue), 3)
json.dump(res, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print("BYDAY", res["by_day"]); print({c: (res["index"][c]["2|main|ex"], res["index"][c]["2|ref|ex"]) for c in NI})

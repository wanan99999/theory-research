# 美股隔夜大涨大跌 × A 股行情阶段（用户划分）→ results2.json
# 阶段边界日：2025-04-07 归震荡期①（当天是关税暴跌日），上升期从 04-08 起；其余按用户给的起止日
import os, json, pickle
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
idx = pickle.load(open(os.path.join(HERE, "cache", "idx2.pkl"), "rb"))
us = pickle.load(open(os.path.join(HERE, "cache", "us.pkl"), "rb"))
N = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
O = pd.DataFrame({c: idx[c]["open"] for c in N}); Cl = pd.DataFrame({c: idx[c]["close"] for c in N})
H = pd.DataFrame({c: idx[c]["high"] for c in N}); L = pd.DataFrame({c: idx[c]["low"] for c in N})
ALL = Cl.index[Cl.index >= "2022-12-01"]
O, Cl, H, L = O.reindex(ALL), Cl.reindex(ALL), H.reindex(ALL), L.reindex(ALL)
PC = Cl.shift(1)
GAP = (O / PC - 1) * 100; RET = (Cl / PC - 1) * 100; INTRA = (Cl / O - 1) * 100
UPO = (H / O - 1) * 100            # 开盘后最多涨多少
DNO = (L / O - 1) * 100            # 开盘后最多再跌多少
FILLD = H >= PC                    # 低开后盘中回到昨收（补缺口）
FILLU = L <= PC                    # 高开后盘中回到昨收
ASOF = str(ALL[-1].date())

U = {}
for k, c in [("spx", "us.INX"), ("ndx", "us.IXIC")]:
    r = us[c]["close"].pct_change(); v = [np.nan]
    for i in range(1, len(ALL)):
        m = (r.index >= ALL[i - 1]) & (r.index < ALL[i])
        v.append((np.prod(1 + r[m].values) - 1) * 100 if m.any() else np.nan)
    U[k] = pd.Series(v, index=ALL)
U = pd.DataFrame(U); WORST = U.min(axis=1); BEST = U.max(axis=1)

REG = [("pre", "此前（参考）", "2023-01-01", "2024-09-23", "参考"),
       ("r1", "震荡期①", "2024-10-15", "2025-04-07", "震荡"),
       ("r2", "上升期①", "2025-04-08", "2025-11-13", "上升"),
       ("r3", "震荡期②", "2025-11-14", "2026-03-23", "震荡"),
       ("r4", "上升期②", "2026-03-24", "2026-05-13", "上升"),
       ("r5", "下行期", "2026-05-14", ASOF, "下行")]
# 用户给的震荡期①从 2024-10-11 起；10-11~10-14 属 9·24 政策冲击期，统一从 10-15 起算
REG[1] = ("r1", "震荡期①", "2024-10-11", "2025-04-07", "震荡")
GROUPS = {"震荡": ["r1", "r3"], "上升": ["r2", "r4"], "下行": ["r5"]}


def days(keys):
    m = np.zeros(len(ALL), bool)
    for k, _, a, b, _ in REG:
        if k in keys:
            m |= (ALL >= a) & (ALL <= b)
    return ALL[m & U.spx.notna().values]


def stat(ev, c, down=True):
    """一组日子、一个指数的全部指标"""
    if len(ev) == 0:
        return None
    g, r, it = GAP.loc[ev, c].dropna(), RET.loc[ev, c].dropna(), INTRA.loc[ev, c].dropna()
    if len(r) == 0:
        return None
    gd = ev[(GAP.loc[ev, c] < 0).values]; gu = ev[(GAP.loc[ev, c] > 0).values]
    o = {"n": int(len(r)), "gap": round(g.mean(), 3), "gap_dn": round((g < 0).mean() * 100, 1), "gap_big": round((g < -1).mean() * 100, 1),
         "intra": round(it.mean(), 3), "intra_up": round((it > 0).mean() * 100, 1),
         "ret": round(r.mean(), 3), "up": round((r > 0).mean() * 100, 1),
         "hi": round(UPO.loc[ev, c].mean(), 3), "lo": round(DNO.loc[ev, c].mean(), 3),
         "n_gd": int(len(gd)), "red": round((RET.loc[gd, c] > 0).mean() * 100, 1) if len(gd) else None,     # 低开后翻红
         "fill_d": round(FILLD.loc[gd, c].mean() * 100, 1) if len(gd) else None,                              # 低开后盘中回到昨收
         "n_gu": int(len(gu)), "green": round((RET.loc[gu, c] < 0).mean() * 100, 1) if len(gu) else None,  # 高开后翻绿
         "fill_u": round(FILLU.loc[gu, c].mean() * 100, 1) if len(gu) else None}
    return o


def pval(a_days, b_days, M, c):
    a, b = M.loc[a_days, c].dropna(), M.loc[b_days, c].dropna()
    return round(float(stats.mannwhitneyu(a, b).pvalue), 4) if len(a) >= 3 and len(b) >= 3 else None


CONDS = {"d1": lambda D: D[(WORST.reindex(D) <= -1).values], "d2": lambda D: D[(WORST.reindex(D) <= -2).values],
         "u1": lambda D: D[(BEST.reindex(D) >= 1).values & (WORST.reindex(D) > -1).values],
         "flat": lambda D: D[(WORST.reindex(D) > -1).values & (BEST.reindex(D) < 1).values]}

res = {"asof": ASOF, "regimes": [{"k": k, "name": nm, "start": a, "end": b, "type": t} for k, nm, a, b, t in REG], "by": {}, "grp": {}}


def one(D):
    out = {"days": int(len(D))}
    for ck, f in CONDS.items():
        ev = f(D); out[ck] = {c: stat(ev, c) for c in N}
        out[ck]["_p"] = {c: {m: pval(ev, CONDS["flat"](D), M, c) for m, M in [("gap", GAP), ("intra", INTRA), ("ret", RET)]} for c in N}
        out[ck]["dates"] = [str(d.date()) for d in ev] if ck == "d2" else None
    return out


for k, *_ in REG:
    res["by"][k] = one(days([k]))
for g, ks in GROUPS.items():
    res["grp"][g] = one(days(ks))
# 不同阶段之间直接比较：美股跌超 1% 的日子，上升期 vs 震荡期 vs 下行期 的盘中涨跌
cmpr = {}
for c in N:
    ev = {g: CONDS["d1"](days(ks)) for g, ks in GROUPS.items()}
    cmpr[c] = {f"{a}_{b}": {m: pval(ev[a], ev[b], M, c) for m, M in [("gap", GAP), ("intra", INTRA), ("ret", RET)]}
               for a, b in [("上升", "震荡"), ("下行", "震荡"), ("上升", "下行")]}
res["between"] = cmpr
# 明细：2024-10 起美股跌超 1% 的每一天
D = days(["r1", "r2", "r3", "r4", "r5"]); ev = CONDS["d1"](D)
rk = {}
for k, nm, a, b, _ in REG:
    for d in ev[(ev >= a) & (ev <= b)]:
        rk[d] = nm
res["list"] = [{"d": str(d.date()), "reg": rk[d], "spx": round(U.spx[d], 2), "ndx": round(U.ndx[d], 2),
                **{c: [None if pd.isna(GAP.at[d, c]) else round(GAP.at[d, c], 2), None if pd.isna(INTRA.at[d, c]) else round(INTRA.at[d, c], 2),
                       None if pd.isna(RET.at[d, c]) else round(RET.at[d, c], 2)] for c in N}} for d in ev]
json.dump(res, open(os.path.join(HERE, "results2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)

KEYS = ["n", "gap", "gap_dn", "intra", "intra_up", "ret", "up", "hi", "lo", "n_gd", "red", "fill_d", "n_gu", "green", "fill_u"]
print("cols", KEYS)
for src, keys in [("by", [k for k, *_ in REG]), ("grp", list(GROUPS))]:
    for k in keys:
        o = res[src][k]
        print("==", k, o["days"])
        for ck in CONDS:
            for c in N:
                s = o[ck][c]
                print("  ", ck, N[c][:2], [s[x] for x in KEYS] if s else None, o[ck]["_p"][c] if ck != "flat" else "")
print("between", json.dumps(cmpr, ensure_ascii=False))

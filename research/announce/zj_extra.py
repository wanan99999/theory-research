"""在 study_zj 结果上补充：画像组合、高价股分年/分板块、平均路径 → results_zj2.json"""
import pandas as pd, numpy as np, json, os
from scipy import stats
import evlib as E

F = pd.read_pickle(os.path.join(E.CACHE, "F_zj.pkl")); B = pd.read_pickle(os.path.join(E.CACHE, "BASE_zj.pkl"))
F["yr"] = F.date.str[:4]
MS = ["d0", "p20", "n20", "p60", "n60"]


def cmpb(x, y):
    o = dict(n=int(len(x)))
    for m in MS:
        a, c = x[m].dropna(), y[m].dropna()
        o[m] = None if len(a) < 10 else dict(mean=round(a.mean(), 3), base=round(c.mean(), 3), up=round((a > 0).mean() * 100, 1), bup=round((c > 0).mean() * 100, 1),
                                              p=round(float(stats.ttest_ind(a, c, equal_var=False).pvalue), 4), n=int(len(a)))
    return o


PROF = [("小微盘 + 高换手 + 近期涨停", lambda d: d.bk.isin(["小盘股", "微盘股"]) & d.turn.isin(["4~8%", "> 8%"]) & d.lu.isin(["1 次涨停", "2 次及以上"])),
        ("小微盘 + 前 60 天已大涨（跑赢超 20%）", lambda d: d.bk.isin(["小盘股", "微盘股"]) & d.pre60.isin(["跑赢 20~50%", "跑赢超 50%"])),
        ("微盘 + 低换手（筹码集中、成交清淡）", lambda d: (d.bk == "微盘股") & d.turn.isin(["< 1%", "1~2%"])),
        ("小微盘 + 低价（< 10 元）", lambda d: d.bk.isin(["小盘股", "微盘股"]) & d.price.isin(["< 5 元", "5~10 元"])),
        ("微盘 + 距高点回撤超 30%", lambda d: (d.bk == "微盘股") & d.dd.isin(["回撤超 50%", "回撤 30~50%"]))]
R = dict(prof=[dict(g=l, **cmpb(F[f(F)], B[f(B)])) for l, f in PROF])
st = F[F.isst]
R["st"] = dict(g="ST 股", **cmpb(st, B))
h, hb = F.price == "> 50 元", B.price == "> 50 元"
R["hp_yr"] = [dict(g=y, **cmpb(F[h & (F.yr == y)], B[hb & (B.year == int(y))])) for y in ["2023", "2024", "2025", "2026"]]
R["hp_bd"] = [dict(g=b, **cmpb(F[h & (F.board == b) & (F.yr >= "2025")], B[hb & (B.board == b) & (B.year >= 2025)])) for b in ["主板", "创业板", "科创板"]]
R["hp_25"] = dict(g="股价 > 50 元 · 2025 年以来", **cmpb(F[h & (F.yr >= "2025")], B[hb & (B.year >= 2025)]))
R["hp_23"] = dict(g="股价 > 50 元 · 2023~2024 年", **cmpb(F[h & (F.yr < "2025")], B[hb & (B.year < 2025)]))
R["lo_25"] = dict(g="股价 ≤ 50 元 · 2025 年以来", **cmpb(F[~h & (F.yr >= "2025")], B[~hb & (B.year >= 2025)]))
R["kc_yr"] = [dict(g=y, **cmpb(F[(F.board == "科创板") & (F.yr == y)], B[(B.board == "科创板") & (B.year == int(y))])) for y in ["2023", "2024", "2025", "2026"]]
R["all"] = dict(g="全部减持预披露", **cmpb(F, B))

# 平均路径（公告前一天收盘 = 0）：全部 / 画像1 / 高价股 2025 起
M = E.Market(); O = -E.W[0]


def path_of(idx):
    A = []
    for i in idx:
        r = F.loc[i]; t = M.t0(r.date); p = M.path(r.col, t)
        if not p: continue
        ar = p["ar"]
        if r.col.startswith("sz30"):
            ar = np.concatenate([ar[:O], [np.nansum(ar[O:O + 2])], ar[O + 2:]])
        A.append(ar[:O + 61])
    m = np.nanmean(np.array(A, dtype=float), 0) * 100
    c = np.nancumsum(m)
    return [round(float(v), 3) for v in c - c[O - 1]]


R["path"] = {"全部减持预披露": path_of(F.index), "小微盘 + 高换手 + 近期涨停": path_of(F[PROF[0][1](F)].index),
             "股价 > 50 元 · 2025 年以来": path_of(F[h & (F.yr >= "2025")].index), "股价 > 50 元 · 2023~2024 年": path_of(F[h & (F.yr < "2025")].index)}
json.dump(R, open(os.path.join(E.HERE, "results_zj2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
for k in ["prof", "hp_yr", "hp_bd", "kc_yr"]:
    for o in R[k]: print(k, o["g"], o["n"], {m: (o[m]["mean"], o[m]["base"], o[m]["p"]) for m in MS if o[m]})
for k in ["hp_25", "hp_23", "lo_25", "all", "st"]:
    o = R[k]; print(k, o["n"], {m: (o[m]["mean"], o[m]["base"], o[m]["p"]) for m in MS if o[m]})
for k, v in R["path"].items(): print(k, v[O], v[O + 20], v[O + 60])

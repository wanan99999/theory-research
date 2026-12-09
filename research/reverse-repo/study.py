# 汇总研究：宣布逆回购后是否会大跌 —— 输出 results.json 供可视化报告使用
import json, os, math
import numpy as np, pandas as pd
import analyze as A          # 公告类事件（招标预告/买断式月度/政策公告）
import daily_ops as O        # 每日交易公告（9:20 盘前）

D = A.D
OUT = os.path.join(os.path.dirname(D), "results.json")
rng = np.random.default_rng(7)
IDX = A.IDX
px = A.px
MAIN0, REF0 = "2023-01-01", "2016-01-01"


def boot_p(x, b, stat):
    """随机抽同样多个普通交易日 5000 次，统计 ≥ 观测值（大跌概率）的比例 → 单侧 p 值"""
    x, b = np.asarray(x), np.asarray(b)
    obs = stat(x)
    sims = np.array([stat(rng.choice(b, len(x), replace=False)) for _ in range(5000)])
    return float((sims >= obs).mean())


def summarize(sub, base, col="ret"):
    x, b = sub[col].dropna().values, base[col].dropna().values
    if len(x) == 0:
        return None
    big = lambda v: (v <= -1).mean()
    return {"n": int(len(x)), "mean": round(float(x.mean()), 3), "base_mean": round(float(b.mean()), 3),
            "up": round(float((x > 0).mean() * 100), 1), "base_up": round(float((b > 0).mean() * 100), 1),
            "big": round(float(big(x) * 100), 1), "base_big": round(float(big(b) * 100), 1),
            "big2": round(float((x <= -2).mean() * 100), 1), "base_big2": round(float((b <= -2).mean() * 100), 1),
            "worst": round(float(x.min()), 2), "p_big": round(boot_p(x, b, big), 3),
            "p_mean_low": round(boot_p(-x, -b, np.mean), 3)}


def table(events, start, end=None, col="ret", dedup="day"):
    """events: DataFrame[code, day, ...]；基准 = 同一区间所有交易日"""
    res = {}
    for code, name in IDX.items():
        base = px[(px.code == code) & (px.date >= start) & ((px.date <= end) if end else True)]
        sub = events[(events.code == code) & (events.day >= start) & ((events.day <= end) if end else True)]
        sub = sub.drop_duplicates(dedup)
        res[code] = summarize(sub, base, col)
    return res


R = {"meta": {"big": "单日跌幅 ≤ -1% 记为大跌；≤ -2% 记为暴跌", "main": MAIN0, "ref": REF0,
              "asof": str(px.date.max().date()), "idx": IDX}}

# ---- 1) 盘后发布：逆回购招标预告（17:00）→ 次日 ----
er = A.er
ev_pre = er[er.kind == "逆回购招标预告"]
span0 = str(ev_pre.day.min().date())
R["pre_announce"] = {"span": span0, "events": int(ev_pre.ts.nunique()),
                     "next_day": table(ev_pre, span0), "next_gap": table(ev_pre, span0, col="gap"),
                     "next_oc": table(ev_pre, span0, col="oc"), "next_3d": table(ev_pre, span0, col="ret3")}
# 按金额分组（≥1万亿 vs 以下）
big_amt = ev_pre[ev_pre.amt >= 10000]
small_amt = ev_pre[ev_pre.amt < 10000]
R["pre_announce"]["by_amt"] = {"ge1w": table(big_amt, span0), "lt1w": table(small_amt, span0)}
R["pre_announce"]["list"] = (ev_pre[ev_pre.code.isin(["sh000001", "sz399006", "sh000688", "sh000016"])]
                             .pivot_table(index=["ts", "day", "amt"], columns="code", values="ret").reset_index()
                             .assign(ts=lambda d: d.ts.astype(str), day=lambda d: d.day.dt.strftime("%Y-%m-%d"))
                             .round(2).to_dict("records"))

# ---- 2) 所有盘后公告（预告 + 买断式月度结果 + 盘后政策公告）→ 次日 ----
ev_after = er[er.seg == "盘后"]
span1 = max(MAIN0, str(ev_after.day.min().date()))
R["after_all"] = {"span": span1, "events": int(ev_after.day.nunique()), "next_day": table(ev_after, span1)}

# ---- 3) 盘前/盘中发布的政策公告（降息、新工具等）：逐条列出 ----
pol = er[(er.kind == "公开市场政策公告")]
R["policy"] = (pol.pivot_table(index=["ts", "seg", "day", "title", "body"], columns="code", values="ret", aggfunc="first")
               .reset_index().assign(ts=lambda d: d.ts.astype(str), day=lambda d: d.day.dt.strftime("%Y-%m-%d"))
               .round(2).to_dict("records"))
intr = er[er.seg == "盘中"]
R["intraday"] = (intr.pivot_table(index=["ts", "title"], columns="code", values="after", aggfunc="first")
                 .reset_index().assign(ts=lambda d: d.ts.astype(str)).round(2).to_dict("records"))

# ---- 4) 每日 9:20 交易公告：按净投放/投放量分组 → 当日 ----
_, day = O.build()
day["day"] = day["date"]
dd = []
for code in IDX:
    p = px[px.code == code][["date", "ret", "gap", "oc", "ret3"]].rename(columns={"date": "day"})
    m = day.merge(p, on="day")
    m["code"] = code
    dd.append(m)
dd = pd.concat(dd)
dd["seg"] = np.where(dd.ts.dt.hour * 60 + dd.ts.dt.minute < 570, "盘前", "盘中")


def bucket_tables(start, end=None):
    out = {}
    for code in IDX:
        g = dd[(dd.code == code) & (dd.day >= start) & ((dd.day <= end) if end else True)]
        if g.empty:
            continue
        q_hi, q_lo = g.net.quantile(0.9), g.net.quantile(0.1)
        gq_hi = g.gross.quantile(0.9)
        base = px[(px.code == code) & (px.date >= start) & ((px.date <= end) if end else True)]
        out[code] = {
            "q_hi": round(float(q_hi)), "q_lo": round(float(q_lo)), "gq_hi": round(float(gq_hi)),
            "net_top10": summarize(g[g.net >= q_hi], base),
            "net_bottom10": summarize(g[g.net <= q_lo], base),
            "gross_top10": summarize(g[g.gross >= gq_hi], base),
            "zero_op": summarize(g[g.gross == 0], base),
            "any_op": summarize(g[g.gross > 0], base),
        }
    return out


R["daily"] = {"main": bucket_tables(MAIN0), "ref": bucket_tables(REF0, "2022-12-31")}
# 净投放分位 vs 当日涨跌（十分位曲线，沪指，主口径）
for code in IDX:
    g = dd[(dd.code == code) & (dd.day >= MAIN0)].copy()
    g["dec"] = pd.qcut(g.net.rank(method="first"), 10, labels=False) + 1
    R.setdefault("deciles", {})[code] = (g.groupby("dec").agg(net_lo=("net", "min"), net_hi=("net", "max"),
                                                              mean=("ret", "mean"), big=("ret", lambda v: (v <= -1).mean() * 100),
                                                              up=("ret", lambda v: (v > 0).mean() * 100), n=("ret", "size"))
                                         .round(2).reset_index().to_dict("records"))
# 相关系数：净投放 vs 当日/次日涨跌
cor = {}
for code in IDX:
    g = dd[(dd.code == code) & (dd.day >= MAIN0)].sort_values("day")
    cor[code] = {"same": round(float(g.net.corr(g.ret)), 3), "same_spear": round(float(g.net.corr(g.ret, method="spearman")), 3)}
R["corr"] = cor
# 日度净投放序列（沪指收盘一起，给图用）
s = dd[(dd.code == "sh000001") & (dd.day >= MAIN0)].sort_values("day")
R["series"] = {"day": s.day.dt.strftime("%Y-%m-%d").tolist(), "net": s.net.round(0).tolist(),
               "gross": s.gross.round(0).tolist(), "ret": s.ret.round(2).tolist()}
R["daily_meta"] = {"notices": int(len(day)), "first": str(day.date.min().date()), "last": str(day.date.max().date()),
                   "time_counts": day.ts.dt.strftime("%H:%M").value_counts().head(6).to_dict()}

json.dump(R, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("written", OUT)

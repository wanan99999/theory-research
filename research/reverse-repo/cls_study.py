# 财联社口径：盘后宣布逆回购 → 次日涨跌，按时期 / 行情状态 / 事前走势 / 加量缩量 等因素拆分
import json, os, re, math
import numpy as np, pandas as pd
import cls_events as C

HERE = os.path.dirname(os.path.abspath(__file__)); D = C.D
IDX = {"sh000016": "上证50", "sh000300": "沪深300", "sh000001": "沪指", "sz399006": "创业板指", "sh000680": "科创综指"}
rng = np.random.default_rng(11)

# ---------- 价格与行情状态（只用当天收盘及以前的数据，次日生效） ----------
px = C.px.copy()
g = px.groupby("code")["close"]
px["ma20"] = g.transform(lambda s: s.rolling(20).mean())
px["ma60"] = g.transform(lambda s: s.rolling(60).mean())
px["ma60_slope"] = px.groupby("code")["ma60"].transform(lambda s: s / s.shift(20) - 1)
px["r5"] = g.transform(lambda s: s / s.shift(5) - 1) * 100
px["r20"] = g.transform(lambda s: s / s.shift(20) - 1) * 100
px["vol20"] = px.groupby("code")["ret"].transform(lambda s: s.rolling(20).std())
px["state"] = np.select([(px.close > px.ma60) & (px.ma60_slope > 0), (px.close < px.ma60) & (px.ma60_slope < 0)], ["上行", "下行"], "震荡")
# 事件反应日用「前一交易日」收盘时的状态
for c in ["state", "r5", "r20", "vol20", "ret"]:
    px["prev_" + c] = px.groupby("code")[c].shift()
px = px[px.date >= "2024-06-01"]

# ---------- 事件 ----------
ev = pd.read_pickle(os.path.join(D, "cls_events.pkl"))
AFTER = ["逆回购·预告（买断式/7天）", "买断式·月度结果", "隔夜逆回购·期间预告", "逆回购机制公告", "逆回购利率调整", "买断式·当日操作"]
ev = ev[ev.kind.isin(AFTER) & (ev.seg == "盘后")].copy()
ev["grp"] = np.where(ev.kind.str.startswith("逆回购·预告"), "预告", np.where(ev.kind == "买断式·月度结果", "月度结果", "其他公告"))
ev = ev.sort_values("ts").drop_duplicates("day", keep="first")   # 同一反应日只算一次

# 买断式：同期限当月到期量（判断加量/缩量续做）
ann = json.load(open(os.path.join(D, "announce.json"), encoding="utf-8"))
ops = []
for r in ann.values():
    b = r["body"].replace(" ", ""); t = r["title"]
    if "买断式" not in b or not r["time"]:
        continue
    ts = pd.Timestamp(r["time"])
    if "业务公告" in t and "招标" not in t:    # 月度结果：操作日按当月 15 日近似
        m = re.search(r"(\d{4})年(\d+)月.{0,6}人民银行以", b)
        if not m:
            continue
        d0 = pd.Timestamp(int(m.group(1)), int(m.group(2)), 15)
    else:
        m = re.search(r"(\d{4})年(\d+)月(\d+)日，中国人民银行将", b)
        if not m:
            continue
        d0 = pd.Timestamp(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    for mon, days_, amt in re.findall(r"(\d+)个月（(\d+)天）[^0-9]{0,20}?(\d+)亿元", b):
        ops.append({"d": d0, "ten": int(mon), "days": int(days_), "amt": float(amt), "ann": ts})
    if not re.search(r"\d+个月（\d+天）[^0-9]{0,20}?\d+亿元", b):
        m2 = re.search(r"开展(\d+)亿元买断式逆回购操作，期限为(\d+)个月（(\d+)天）", b)
        if m2:
            ops.append({"d": d0, "ten": int(m2.group(2)), "days": int(m2.group(3)), "amt": float(m2.group(1)), "ann": ts})
ops = pd.DataFrame(ops).drop_duplicates(["d", "ten", "amt"])
ops["mat"] = ops.d + pd.to_timedelta(ops.days, unit="D")
ops["ym"] = ops.d.dt.to_period("M"); ops["mat_ym"] = ops.mat.dt.to_period("M")
mat = ops.groupby(["mat_ym", "ten"]).amt.sum()
ops["maturing"] = [mat.get((ym, t), 0.0) for ym, t in zip(ops.ym, ops.ten)]
ops["net"] = ops.amt - ops.maturing
ops.to_pickle(os.path.join(D, "outright_ops.pkl"))


def op_net(e):
    if e.grp != "预告" or "买断式" not in e["head"]:
        return np.nan
    o = ops[(ops.ann - e.ts).abs() < pd.Timedelta(hours=6)]
    return o.net.sum() if len(o) else np.nan


ev["net"] = ev.apply(op_net, axis=1)

rows = []
PXI = px.set_index(["code", "date"])
for _, e in ev.iterrows():
    for c, n in IDX.items():
        if (c, e.day) not in PXI.index:
            continue
        r = PXI.loc[(c, e.day)]
        rows.append({"ts": e.ts, "day": e.day, "grp": e.grp, "kind": e.kind, "head": e["head"], "amt": e.amt, "net": e.net,
                     "code": c, "ret": r.ret, "gap": r.gap, "oc": r.oc, "state": r.prev_state, "r5": r.prev_r5,
                     "r20": r.prev_r20, "vol20": r.prev_vol20, "ret0": r.prev_ret})
E = pd.DataFrame(rows)
P3 = "2026-09-01"
E["period"] = np.select([E.day < "2025-06-01", E.day < P3], ["2024-10~2025-05", "2025-06~2026-08"], "2026-09 至今")
px["period"] = np.select([px.date < "2025-06-01", px.date < P3], ["2024-10~2025-05", "2025-06~2026-08"], "2026-09 至今")
px = px[px.date >= "2024-10-08"]
pb = px[~px.date.isin(set(E.day))]                   # 对照：去掉所有盘后逆回购公告的反应日


def boot_p(x, b, stat):
    """从基准日子里随机抽同样天数 4000 次（向量化），统计 ≥ 观测值的比例"""
    obs = stat(x[None, :])[0]
    sims = stat(b[rng.integers(0, len(b), (4000, len(x)))])
    return float((sims >= obs).mean())


def summ(x, b):
    x, b = np.asarray(x, float), np.asarray(b, float)
    x, b = x[~np.isnan(x)], b[~np.isnan(b)]
    if len(x) == 0:
        return None
    big = lambda v: (v <= -1).mean(axis=-1)
    dn = lambda v: (v < 0).mean(axis=-1)
    mean = lambda v: v.mean(axis=-1)
    return {"n": int(len(x)), "mean": round(float(x.mean()), 2), "base_mean": round(float(b.mean()), 2),
            "down": round(float(dn(x) * 100), 1), "base_down": round(float(dn(b) * 100), 1),
            "big": round(float(big(x) * 100), 1), "base_big": round(float(big(b) * 100), 1),
            "p_big": round(boot_p(x, b, big), 3) if len(x) >= 3 else None, "p_down": round(boot_p(x, b, dn), 3) if len(x) >= 3 else None,
            "p_low": round(boot_p(-x, -b, mean), 3) if len(x) >= 3 else None}


R = {"asof": str(px.date.max().date()), "idx": IDX}
main = E[E.grp.isin(["预告", "月度结果"])]           # 「宣布买断式/7天逆回购」主事件
allA = E                                              # 所有盘后逆回购公告

# 1) 分时期
R["period"] = {}
for name, sub in [("main", main), ("all", allA)]:
    R["period"][name] = {}
    for per in ["2024-10~2025-05", "2025-06~2026-08", "2026-09 至今", "全部"]:
        R["period"][name][per] = {}
        for c in IDX:
            s = sub[(sub.code == c) & ((sub.period == per) if per != "全部" else True)]
            b = pb[(pb.code == c) & ((pb.period == per) if per != "全部" else True)]
            R["period"][name][per][c] = summ(s.ret, b.ret)

# 2) 行情状态（反应日前一天的状态）：事件 vs 同状态普通日子
R["state"] = {}
for c in IDX:
    R["state"][c] = {}
    for st in ["上行", "震荡", "下行"]:
        s = main[(main.code == c) & (main.state == st)]
        b = pb[(pb.code == c) & (pb.prev_state == st)]
        R["state"][c][st] = summ(s.ret, b.ret)
# 近期事件所处状态
R["state_recent"] = main[main.day >= P3].pivot_table(index="day", columns="code", values="state", aggfunc="first").reset_index().assign(day=lambda d: d.day.dt.strftime("%Y-%m-%d")).to_dict("records")
# 各时期行情状态占比（创业板、沪指）
R["state_mix"] = {c: px[px.code == c].groupby("period").prev_state.value_counts(normalize=True).round(3).unstack().fillna(0).to_dict("index") for c in ["sz399006", "sh000001", "sh000680", "sh000016"]}

# 3) 事前走势：反应日前 5 日涨跌
R["pre5"] = {}
for c in IDX:
    R["pre5"][c] = {}
    for lab, cond, bcond in [("事前5日下跌", main.r5 < 0, pb.prev_r5 < 0), ("事前5日上涨", main.r5 >= 0, pb.prev_r5 >= 0)]:
        R["pre5"][c][lab] = summ(main[(main.code == c) & cond].ret, pb[(pb.code == c) & bcond].ret)

# 4) 波动率高低（20 日波动 前一半/后一半，按该指数 2024-10 以来中位数）
R["vol"] = {}
for c in IDX:
    med = px[px.code == c].prev_vol20.median()
    R["vol"][c] = {lab: summ(main[(main.code == c) & cond].ret, pb[(pb.code == c) & bcond].ret)
                   for lab, cond, bcond in [("高波动", main.vol20 > med, pb.prev_vol20 > med), ("低波动", main.vol20 <= med, pb.prev_vol20 <= med)]}

# 5) 买断式 加量/缩量续做
R["net"] = {}
for c in IDX:
    s = main[(main.code == c) & main.net.notna()]
    b = pb[pb.code == c]
    R["net"][c] = {"加量（净投放>0）": summ(s[s.net > 0].ret, b.ret), "缩量或等量（净投放≤0）": summ(s[s.net <= 0].ret, b.ret)}

# 6) 金额、期限
R["amt"] = {c: {"≥1万亿": summ(main[(main.code == c) & (main.amt >= 10000)].ret, pb[pb.code == c].ret),
                "<1万亿": summ(main[(main.code == c) & (main.amt < 10000)].ret, pb[pb.code == c].ret)} for c in IDX}
R["tenor"] = {c: {"3个月": summ(main[(main.code == c) & main["head"].str.contains("3个月")].ret, pb[pb.code == c].ret),
                  "6个月": summ(main[(main.code == c) & main["head"].str.contains("6个月")].ret, pb[pb.code == c].ret)} for c in IDX}
R["weekday"] = {c: {"周一反应（周五公告）": summ(main[(main.code == c) & (main.day.dt.weekday == 0)].ret, pb[(pb.code == c) & (pb.date.dt.weekday == 0)].ret),
                    "周二至周五": summ(main[(main.code == c) & (main.day.dt.weekday > 0)].ret, pb[(pb.code == c) & (pb.date.dt.weekday > 0)].ret)} for c in IDX}

# 7) 近期：公告日 vs 非公告日（2026-09 起）
rec = px[px.date >= P3]
eds = set(main[main.day >= P3].day)
R["recent_split"] = {c: {"公告次日": summ(rec[(rec.code == c) & rec.date.isin(eds)].ret, rec[rec.code == c].ret),
                         "其他日子": summ(rec[(rec.code == c) & ~rec.date.isin(eds)].ret, rec[rec.code == c].ret)} for c in IDX}
# 近期指数走势（给图用）
R["recent_px"] = {c: px[(px.code == c) & (px.date >= "2026-06-01")][["date", "close"]].assign(date=lambda d: d.date.dt.strftime("%Y-%m-%d")).values.tolist() for c in ["sz399006", "sh000001", "sh000680", "sh000016"]}

# 8) 事件明细
W = main.pivot_table(index="ts", columns="code", values="ret", aggfunc="first").reset_index()
W = W.merge(main.drop_duplicates("ts")[["ts", "day", "grp", "head", "amt", "net"]], on="ts", how="left")
S = main.pivot_table(index="day", columns="code", values="state", aggfunc="first")
W["st_cy"] = W.day.map(S["sz399006"]); W["st_sh"] = W.day.map(S["sh000001"])
R5 = main.pivot_table(index="day", columns="code", values="r5", aggfunc="first")
W["r5_cy"] = W.day.map(R5["sz399006"])
W = W.sort_values("ts")
R["events"] = W.assign(ts=W.ts.dt.strftime("%Y-%m-%d %H:%M"), day=W.day.dt.strftime("%Y-%m-%d")).round(2).replace({np.nan: None}).to_dict("records")
R["ops"] = ops.assign(d=ops.d.dt.strftime("%Y-%m-%d"), mat=ops.mat.dt.strftime("%Y-%m-%d"), ann=ops.ann.astype(str), ym=ops.ym.astype(str), mat_ym=ops.mat_ym.astype(str)).to_dict("records")
R["counts"] = {"cls_items": len(json.load(open(os.path.join(D, "cls.json"), encoding="utf-8"))), "main": int(main.day.nunique()), "all": int(allA.day.nunique())}

json.dump(R, open(os.path.join(HERE, "cls_results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)

if __name__ == "__main__":
    pd.set_option("display.width", 250)
    print(R["counts"])
    for k in ["period"]:
        for per, t in R[k]["main"].items():
            print("==", per)
            for c, v in t.items(): print("  ", IDX[c], v)
    for k in ["state", "pre5", "vol", "net", "amt", "tenor", "weekday", "recent_split"]:
        print("=====", k)
        for c, t in R[k].items():
            for lab, v in t.items():
                if v: print("  ", IDX[c], lab, {x: v[x] for x in ["n", "mean", "base_mean", "down", "base_down", "big", "base_big", "p_big"]})
    print(pd.DataFrame(R["events"])[["day", "grp", "amt", "net", "sh000016", "sh000001", "sz399006", "sh000680", "st_cy", "st_sh", "r5_cy"]].to_string())
    print(R["state_mix"])

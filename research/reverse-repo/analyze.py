# 宣布逆回购后是否会大跌？——按发布时点（盘前/盘中/盘后）区分反应窗口，分指数统计
import json, re, os, math
import numpy as np, pandas as pd

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
IDX = {"sh000016": "上证50(大盘股)", "sh000300": "沪深300", "sh000001": "沪指", "sz399006": "创业板指", "sh000688": "科创50"}
BIG = -1.0  # 大跌阈值：单日跌幅 ≤ -1%
BIG2 = -2.0

px = pd.read_pickle(os.path.join(D, "idx_daily.pkl"))
px = px.sort_values(["code", "date"])
px["ret"] = px.groupby("code")["close"].pct_change() * 100
px["gap"] = (px["open"] / px.groupby("code")["close"].shift() - 1) * 100
px["oc"] = (px["close"] / px["open"] - 1) * 100
px["ret3"] = (px.groupby("code")["close"].shift(-2) / px.groupby("code")["close"].shift() - 1) * 100  # 当日起3天累计
days = sorted(px[px.code == "sh000001"]["date"].unique())
days = pd.DatetimeIndex(days)
m60 = pd.read_pickle(os.path.join(D, "idx_60m.pkl"))


def react_day(ts):
    """按发布时间返回 (反应交易日, 时段)。盘前<9:30 → 当日；9:30-15:00 → 当日(盘中)；≥15:00 或非交易日 → 下一交易日"""
    d = pd.Timestamp(ts.date())
    hm = ts.hour * 60 + ts.minute
    if d in days and hm < 9 * 60 + 30:
        return d, "盘前"
    if d in days and hm < 15 * 60:
        return d, "盘中"
    nxt = days[days > d]
    return (nxt[0] if len(nxt) else None), "盘后"


def intraday_after(code, ts):
    """盘中发布：从发布前最后一根60分钟K收盘 到 当日收盘 的涨跌幅"""
    g = m60[(m60.code == code) & (m60.day.dt.date == ts.date())].sort_values("day")
    if g.empty:
        return np.nan
    before = g[g.day <= ts]
    base = before.iloc[-1]["close"] if len(before) else g.iloc[0]["open"]
    return (g.iloc[-1]["close"] / base - 1) * 100


def stats(sub, base, col="ret"):
    x = sub[col].dropna()
    b = base[col].dropna()
    n = len(x)
    if n == 0:
        return {}
    p_big, p_base = (x <= BIG).mean(), (b <= BIG).mean()
    # 二项检验近似（正态）：事件日大跌概率是否显著高于基准
    se = math.sqrt(p_base * (1 - p_base) / n) if 0 < p_base < 1 else np.nan
    z = (p_big - p_base) / se if se else np.nan
    t = (x.mean() - b.mean()) / (x.std(ddof=1) / math.sqrt(n)) if n > 2 else np.nan
    return {"n": n, "mean": round(x.mean(), 3), "base_mean": round(b.mean(), 3), "up": round((x > 0).mean() * 100, 1),
            "base_up": round((b > 0).mean() * 100, 1), "big": round(p_big * 100, 1), "base_big": round(p_base * 100, 1),
            "big2": round((x <= BIG2).mean() * 100, 1), "base_big2": round((b <= BIG2).mean() * 100, 1),
            "worst": round(x.min(), 2), "z_big": round(z, 2) if z == z else None, "t_mean": round(t, 2) if t == t else None}


def body_amount(b):
    m = re.search(r"开展(\d+)亿元", b.replace(" ", ""))
    return int(m.group(1)) if m else None


# ---------- 事件1：逆回购招标公告 / 买断式逆回购公告 / 公开市场业务公告 ----------
ann = json.load(open(os.path.join(D, "announce.json"), encoding="utf-8"))
ev = []
for h, r in ann.items():
    if not r["time"]:
        continue
    ts = pd.Timestamp(r["time"])
    title = r["title"]
    body = r["body"].replace(" ", "")
    if "招标公告" in title:
        kind = "逆回购招标预告"
    elif "买断式逆回购业务公告" in title:
        kind = "买断式逆回购月度结果"
    else:
        if re.search(r"逆回购|利率|流动性", body) and not re.search(r"一级交易商(名单|考评)|综合评估", body):
            kind = "公开市场政策公告"
        else:
            continue
    ev.append({"ts": ts, "kind": kind, "title": title, "amt": body_amount(body), "body": body[5:120]})
ev = pd.DataFrame(ev).sort_values("ts")

rows = []
for _, e in ev.iterrows():
    d, seg = react_day(e.ts)
    if d is None:
        continue
    for code, name in IDX.items():
        r = px[(px.code == code) & (px.date == d)]
        if r.empty or pd.isna(r.iloc[0]["ret"]):
            continue
        r = r.iloc[0]
        rec = {"ts": e.ts, "kind": e.kind, "seg": seg, "day": d, "code": code, "idx": name, "amt": e.amt,
               "ret": r.ret, "gap": r.gap, "oc": r.oc, "ret3": r.ret3, "title": e.title, "body": e.body}
        if seg == "盘中":
            rec["after"] = intraday_after(code, e.ts)
        rows.append(rec)
er = pd.DataFrame(rows)
er.to_pickle(os.path.join(D, "events_announce.pkl"))

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30); pd.set_option("display.max_rows", 300)
    print(ev.groupby("kind").size())
    print(er.groupby(["kind", "seg"]).ts.nunique())
    for start in ["2023-01-01"]:
        base = px[px.date >= start]
        print("\n=== 盘后发布的逆回购招标预告 → 次日 (基准: 2023 起全部交易日) ===")
        for code, name in IDX.items():
            sub = er[(er.code == code) & (er.kind == "逆回购招标预告")]
            print(name, stats(sub, base[base.code == code]))
        print("\n=== 全部盘后公告（预告+月度结果+政策）→ 次日 ===")
        for code, name in IDX.items():
            sub = er[(er.code == code) & (er.seg == "盘后")].drop_duplicates("day")
            print(name, stats(sub, base[base.code == code]))
    print(er[(er.seg != "盘后")][["ts", "kind", "seg", "idx", "ret", "gap", "oc", "after", "body"]].to_string())

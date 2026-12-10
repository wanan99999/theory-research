# 交割日研究 · 数据准备：三大指数日线（腾讯）、交割日日历、全 A 每日上涨/下跌家数
# 输出 cache/idx.pkl、cache/breadth.pkl、cache/days.pkl
import os, sys, json, pickle, urllib.request
import pandas as pd, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(HERE, "cache"); os.makedirs(C, exist_ok=True)
END = pd.Timestamp("2026-12-08")
IDX = {"sh000001": "上证指数", "sz399001": "深证成指", "sz399006": "创业板指", "sh000680": "科创综指"}
SM = r"D:\signal-monitor\cache"


def kline(code):
    if code == "sh000680":                     # 科创综指：腾讯只有 2025 年发布后的数据，新浪有 2020 年起的回溯数据
        import akshare as ak
        df = ak.stock_zh_index_daily(symbol=code)[["date", "open", "close", "high", "low"]]
        df["date"] = pd.to_datetime(df["date"]); df = df.set_index("date").astype(float)
        return df[df.index <= END]
    out = []
    for s, e in [("2014-01-01", "2019-12-31"), ("2020-01-01", "2026-12-31")]:
        u = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=%s,day,%s,%s,2000,qfq" % (code, s, e)
        d = json.loads(urllib.request.urlopen(u, timeout=30).read())["data"][code]
        out += d.get("day") or d.get("qfqday")
    df = pd.DataFrame([r[:5] for r in out], columns=["date", "open", "close", "high", "low"])
    df["date"] = pd.to_datetime(df["date"]); df = df.drop_duplicates("date").set_index("date").astype(float)
    return df[df.index <= END]


idx = {c: kline(c) for c in IDX}
pickle.dump(idx, open(os.path.join(C, "idx.pkl"), "wb"))
days = idx["sh000001"].index
print("index", {c: (d.index[0].date(), d.index[-1].date(), len(d)) for c, d in idx.items()})


# 交割日：股指期货 / 中金所股指期权 = 到期月第三个周五；ETF 期权 = 到期月第四个周三；遇休市顺延到下一交易日
def nth(y, m, wd, n):
    d = pd.Timestamp(y, m, 1); d += pd.Timedelta(days=(wd - d.weekday()) % 7); d += pd.Timedelta(weeks=n - 1)
    nx = days[days >= d]
    return nx[0] if len(nx) else None


rows = []
for y in range(2015, 2027):
    for m in range(1, 13):
        f = nth(y, m, 4, 3); o = nth(y, m, 2, 4)
        if f is not None and f <= END and f >= pd.Timestamp("2015-01-01"):
            rows.append({"date": f, "kind": "fut", "quarter": m in (3, 6, 9, 12), "shift": f.weekday() != 4})
        # 50ETF 期权 2015-02 上市
        if o is not None and o <= END and o >= pd.Timestamp("2015-02-25"):
            rows.append({"date": o, "kind": "opt", "quarter": m in (3, 6, 9, 12), "shift": o.weekday() != 2})
D = pd.DataFrame(rows)
pickle.dump(D, open(os.path.join(C, "days.pkl"), "wb"))
print(D.groupby("kind").size(), D[D["shift"]].head())

# 上涨/下跌家数：信号引擎的全 A 缓存（前复权 = 收盘 / 复权因子）。2021-11 ~ 2026-11-25 用回测底库，之后用实盘缓存
def rets(p):
    H = pickle.load(open(p, "rb"))
    adj = H["close"] / H["fac"]
    return adj.pct_change(fill_method=None)


a = rets(os.path.join(SM, "bt", "hist.pkl")); b = rets(os.path.join(SM, "hist.pkl"))
r = pd.concat([a.iloc[1:], b[b.index > a.index[-1]]])
r = r[r.index <= END]
br = pd.DataFrame({"up": (r > 0.0001).sum(1), "down": (r < -0.0001).sum(1), "n": r.notna().sum(1),
                   "lim_up": (r > 0.095).sum(1), "lim_dn": (r < -0.095).sum(1), "med": r.median(1) * 100})
br["flat"] = br["n"] - br["up"] - br["down"]
pickle.dump(br, open(os.path.join(C, "breadth.pkl"), "wb"))
print(br.tail(3)); print(br.describe().round(1))

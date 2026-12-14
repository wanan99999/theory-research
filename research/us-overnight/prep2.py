# 分行情阶段研究用：三大指数日线 OHLC 更新到最新（腾讯；科创综指 = 新浪回溯 + 腾讯近期覆盖）→ cache/idx2.pkl；美股同时刷新
import os, json, pickle, time, urllib.request
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))


def tx(code):
    rows = []
    for s, e in [("2014-01-01", "2019-12-31"), ("2020-01-01", "2026-12-31")]:
        u = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=%s,day,%s,%s,2000,qfq" % (code, s, e)
        d = json.loads(urllib.request.urlopen(u, timeout=30).read())["data"][code]
        rows += d.get("day") or d.get("qfqday") or []
        time.sleep(0.5)
    df = pd.DataFrame([r[:5] for r in rows], columns=["date", "open", "close", "high", "low"])
    df["date"] = pd.to_datetime(df["date"])
    return df.drop_duplicates("date").set_index("date").astype(float).sort_index()


idx = {c: tx(c) for c in ["sh000001", "sz399006"]}
import akshare as ak
s = ak.stock_zh_index_daily(symbol="sh000680")[["date", "open", "close", "high", "low"]]
s["date"] = pd.to_datetime(s["date"]); s = s.set_index("date").astype(float)
t = tx("sh000680")
idx["sh000680"] = t.combine_first(s).sort_index()
for c, d in idx.items():
    print(c, d.index[0].date(), d.index[-1].date(), len(d))
pickle.dump(idx, open(os.path.join(HERE, "cache", "idx2.pkl"), "wb"))

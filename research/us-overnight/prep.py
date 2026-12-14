# 美股指数日线（腾讯财经）→ cache/us.pkl
import os, json, pickle, time, urllib.request
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
def kline(code):
    rows = []
    for y0, y1 in [("2014-01-01", "2019-12-31"), ("2020-01-01", "2026-12-31")]:
        u = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=%s,day,%s,%s,2000,qfq" % (code, y0, y1)
        rows += json.loads(urllib.request.urlopen(u, timeout=30).read())["data"][code]["day"]
        time.sleep(1)
    d = pd.DataFrame([r[:5] for r in rows], columns=["date", "open", "close", "high", "low"])
    d["date"] = pd.to_datetime(d.date)
    return d.drop_duplicates("date").set_index("date").astype(float).sort_index()
us = {c: kline(c) for c in ["us.INX", "us.IXIC"]}
for c, d in us.items():
    print(c, d.index[0].date(), d.index[-1].date(), len(d))
pickle.dump(us, open(os.path.join(HERE, "cache", "us.pkl"), "wb"))

# A 股新股发行明细（东方财富数据中心 RPTA_APP_IPOAPPLY）→ cache/ipo.pkl
import os, json, pickle, time, urllib.request, urllib.parse
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
COLS = "SECURITY_CODE,SECURITY_NAME,APPLY_DATE,LISTING_DATE,TOTAL_RAISE_FUNDS,ISSUE_NUM,ISSUE_PRICE,MARKET"
rows, p = [], 1
while True:
    q = urllib.parse.urlencode({"reportName": "RPTA_APP_IPOAPPLY", "columns": COLS, "pageSize": 500, "pageNumber": p,
                                "sortColumns": "APPLY_DATE", "sortTypes": -1})
    r = json.loads(urllib.request.urlopen("https://datacenter-web.eastmoney.com/api/data/v1/get?" + q, timeout=30).read())["result"]
    rows += r["data"]
    if p >= r["pages"]:
        break
    p += 1; time.sleep(0.5)
d = pd.DataFrame(rows)
d["APPLY_DATE"] = pd.to_datetime(d.APPLY_DATE); d["LISTING_DATE"] = pd.to_datetime(d.LISTING_DATE)
print(len(d), d.APPLY_DATE.min(), d.APPLY_DATE.max()); print(d.MARKET.value_counts(dropna=False))
pickle.dump(d, open(os.path.join(HERE, "cache", "ipo.pkl"), "wb"))

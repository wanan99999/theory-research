# 财联社电报搜索：抓 2024-09 至今所有「逆回购」「买断式逆回购」相关电报（含发布时间，北京时间）
import hashlib, json, os, time, urllib.request, re, datetime

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
UA = {"User-Agent": "Mozilla/5.0 Chrome/120", "Content-Type": "application/json", "Referer": "https://www.cls.cn/"}
Q = {"app": "CailianpressWeb", "os": "web", "sv": "8.4.6"}
BJ = datetime.timezone(datetime.timedelta(hours=8))
START = datetime.datetime(2024, 9, 1, tzinfo=BJ).timestamp()


def sign(p):
    s = "&".join(f"{k}={p[k]}" for k in sorted(p))
    return hashlib.md5(hashlib.sha1(s.encode()).hexdigest().encode()).hexdigest()


URL = "https://www.cls.cn/api/sw?" + "&".join(f"{k}={v}" for k, v in Q.items()) + "&sign=" + sign(Q)


def search(kw, page, rn=20):
    body = {"type": "telegram", "keyword": kw, "page": page, "rn": rn, **Q}
    for i in range(4):
        try:
            req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers=UA)
            return json.loads(urllib.request.urlopen(req, timeout=20).read().decode())["data"]["telegram"]
        except Exception as e:
            time.sleep(2 + 3 * i)
    raise RuntimeError(kw, page)


out = {}
for kw in ["买断式逆回购", "央行 逆回购", "逆回购"]:
    page, total = 0, None
    while True:
        r = search(kw, page)
        total = r["total_num"]
        rows = r["data"] or []
        if not rows:
            break
        oldest = min(x["time"] for x in rows)
        for x in rows:
            if x["time"] < START:
                continue
            txt = re.sub(r"</?em>", "", x.get("descr") or "")
            out[x["id"]] = {"id": x["id"], "ts": datetime.datetime.fromtimestamp(x["time"], BJ).strftime("%Y-%m-%d %H:%M"),
                            "title": re.sub(r"</?em>", "", x.get("title") or ""), "text": txt, "kw": kw}
        print(kw, page, len(rows), datetime.datetime.fromtimestamp(oldest, BJ).date(), "total", total, "kept", len(out), flush=True)
        if oldest < START or (page + 1) * 20 >= total:
            break
        page += 1
        time.sleep(0.6)
json.dump(sorted(out.values(), key=lambda x: x["ts"]), open(os.path.join(D, "cls.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("done", len(out))

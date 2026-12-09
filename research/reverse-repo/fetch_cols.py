# 抓「公开市场逆回购招标公告」(5492845) 与「公开市场业务公告」(125469) 全部，含标题/发布时间/正文
import re, os, json, time
# 抓取人民银行「公开市场业务交易公告」全部列表与正文（含发布时间），缓存到 cache/
import re, os, json, time, sys, urllib.request, ssl
BASE = "https://www.pbc.gov.cn"
COL = "/zhengcehuobisi/125207/125213/125431/125475/"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120"}
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
ctx = ssl.create_default_context()
def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25, context=ctx) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception:
            time.sleep(2 + 3 * i)
    raise RuntimeError(url)
def strip(t):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t))
P = "/zhengcehuobisi/125207/125213/125431/"
out = {}
for col in ["5492845", "125469"]:
    first = get(BASE + P + col + "/index.html")
    last = re.findall(r"/(\w+)-(\d+)\.html'\)\"[^>]*>尾页", first)
    pages = [BASE + P + col + "/index.html"]
    if last:
        pid, n = last[0]
        pages += [BASE + P + col + f"/{pid}-{i}.html" for i in range(2, int(n) + 1)]
    items = []
    for u in pages:
        t = first if u.endswith("index.html") and u == pages[0] else get(u)
        items += re.findall(r'href="(' + P + col + r'/\d+/index.html)"[^>]*>([^<]{2,80})<', t)
        time.sleep(0.3)
    for h, title in items:
        s = strip(get(BASE + h))
        m = re.search(r"文章来源：\s*(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", s)
        k = s.find("打印本页")
        body = s[k + 4:s.find("打印本页", k + 4)] if k >= 0 else ""
        out[h] = {"col": col, "title": title.strip(), "time": m.group(1) if m else None, "body": body.strip()[:2000]}
        time.sleep(0.25)
    print(col, len(items), flush=True)
json.dump(out, open(os.path.join(D, "announce.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("done", len(out))

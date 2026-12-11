import pandas as pd, numpy as np, evlib as E
M = E.Market(); ev = pd.read_pickle(E.CACHE + "/events.pkl")
rows = []
for i, x in ev.iterrows():
    p = M.path(x.col, M.t0(x.date))
    if p: rows.append((i, p))
P = {i: p for i, p in rows}
ev = ev.loc[list(P)]
AR = np.array([P[i]["ar"] for i in ev.index]); BK = np.array([P[i]["bk"] for i in ev.index])
np.save(E.CACHE + "/ar.npy", AR); ev.assign(bk=BK, ag0=[P[i]["ag0"] for i in ev.index], pre20=[P[i]["pre20"] for i in ev.index], mv=[P[i]["mv"] for i in ev.index]).to_pickle(E.CACHE + "/ev2.pkl")
o = 10
for t in ev.type.unique():
    m = (ev.type == t).values
    print(t, m.sum(), "day-3..+3:", " ".join("%+.2f" % v for v in np.nanmean(AR[m, o-3:o+4], 0) * 100))
    for k in range(4):
        mm = m & (BK == k); a = AR[mm]
        c = lambda s, e: np.nanmean(np.nansum(a[:, o+s:o+e+1], 1)) * 100
        print("   %s n=%4d d0 %+.2f  d1-5 %+.2f d1-20 %+.2f d1-60 %+.2f  pre20 %+.2f" % (E.BNAMES[k], mm.sum(), c(0, 0), c(1, 5), c(1, 20), c(1, 60), c(-20, -1)))

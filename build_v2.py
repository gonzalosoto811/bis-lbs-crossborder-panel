import sys, zipfile, pathlib
import numpy as np, pandas as pd

MIN_LAG_STOCK = 100.0
raw, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
z = zipfile.ZipFile(raw / "WS_LBS_D_PUB_csv_flat.zip"); name = z.namelist()[0]
with z.open(name) as f: cols = pd.read_csv(f, nrows=0).columns.tolist()
col = lambda p: next((c for c in cols if c.startswith(p)), None)
code = lambda s: s.astype(str).str.split(":").str[0].str.strip()

names = ["L_MEASURE","L_POSITION","L_INSTR","L_DENOM","L_PARENT_CTY","L_REP_BANK_TYPE","L_CP_SECTOR",
         "L_POS_TYPE","L_CURR_TYPE","L_REP_CTY","L_CP_COUNTRY","TIME_PERIOD","OBS_VALUE","OBS_STATUS","OBS_PRE_BREAK"]
K = {k: col(k) for k in names}
KEEP = {"L_MEASURE":{"S","F"}, "L_POSITION":{"C","L"}, "L_INSTR":{"A"}, "L_DENOM":{"TO1"}, "L_PARENT_CTY":{"5J"},
        "L_REP_BANK_TYPE":{"A"}, "L_CP_SECTOR":{"A","B","N"}, "L_POS_TYPE":{"N"}, "L_CURR_TYPE":{"A"}}
parts = []
with z.open(name) as f:
    for ch in pd.read_csv(f, usecols=[c for c in K.values() if c], dtype=str, chunksize=1_000_000):
        m = pd.Series(True, index=ch.index)
        for k, v in KEEP.items():
            if K[k]: m &= code(ch[K[k]]).isin(v)
        if m.any(): parts.append(ch[m])
df = pd.concat(parts, ignore_index=True)

d = pd.DataFrame({"rep":code(df[K["L_REP_CTY"]]), "cp":code(df[K["L_CP_COUNTRY"]]),
    "pos":code(df[K["L_POSITION"]]), "sector":code(df[K["L_CP_SECTOR"]]), "measure":code(df[K["L_MEASURE"]]),
    "quarter":df[K["TIME_PERIOD"]].str.slice(0,7), "v":pd.to_numeric(df[K["OBS_VALUE"]], errors="coerce"),
    "status":code(df[K["OBS_STATUS"]]), "pre_break":pd.to_numeric(df[K["OBS_PRE_BREAK"]], errors="coerce")})
d = d[d.quarter.str.match(r"^\d{4}-Q[1-4]$", na=False) & d.v.notna()].copy()

key = ["rep","cp","pos","sector","measure","quarter"]
nd = int(d.duplicated(key).sum()); print("rows:", len(d), "| duplicate keys remaining:", nd)
if nd:
    d[d.duplicated(key, keep=False)].to_csv(out / "dups_remaining.csv", index=False)
    sys.exit("Duplicates remain - see dups_remaining.csv")

k4 = ["rep","cp","pos","sector"]
s = d[d.measure=="S"].drop(columns="measure").rename(columns={"v":"stock"})
f = d[d.measure=="F"][k4+["quarter","v"]].rename(columns={"v":"flow"})
p = s.merge(f, on=k4+["quarter"], how="outer")
p["t"] = p.quarter.str[:4].astype(int)*4 + p.quarter.str[-1].astype(int)
p = p.sort_values(k4+["t"]).reset_index(drop=True)
g = p.groupby(k4)
p["lag_stock"] = g.stock.shift(); p["lag_gap"] = g.t.diff()
p.loc[p.lag_gap!=1, "lag_stock"] = np.nan
p["flow_rate"] = p.flow / p.lag_stock
p["flow_flag"] = np.select([p.flow.isna(), p.lag_stock.isna()|(p.lag_stock<MIN_LAG_STOCK), p.flow_rate.abs()>1],
                           ["no_flow","thin_or_no_lag","extreme"], default="ok")
p["is_break"] = p.status.eq("B")
p["rep_aggregate"] = p.rep.str[0].str.isdigit(); p["cp_aggregate"] = p.cp.str[0].str.isdigit()

qmax = p.quarter.max()
rr = (p[(p.pos=="C")&(p.sector=="A")&p.stock.notna()].groupby("rep")
      .agg(first=("quarter","min"), last=("quarter","max"), n=("quarter","nunique")))
rr["core"] = (rr["first"]<="1983-Q4") & (rr["last"]==qmax) & (~rr.index.str[0].str.isdigit())
rr.to_csv(out / "hbcc_v2_reporters.csv")
p["core_reporter"] = p.rep.map(rr.core).fillna(False).astype(bool)

cl = p[(p.pos=="C")&p.sector.isin(["A","N"])][["rep","cp","sector","quarter","stock"]].rename(columns={"stock":"claims"})
li = (p[(p.pos=="L")&p.sector.isin(["A","N"])][["rep","cp","sector","quarter","stock"]]
      .rename(columns={"rep":"cp","cp":"rep","stock":"mirror_liab"}))
w = cl.merge(li, on=["rep","cp","sector","quarter"], how="inner")
w = w[(w.claims>0)&(w.mirror_liab>0)].copy(); w["wedge_log"] = np.log(w.claims/w.mirror_liab)

q = (p[p.sector.isin(["A","B","N"])].pivot_table(index=["rep","cp","pos","quarter"], columns="sector", values="stock", aggfunc="first")
       .dropna(subset=["A","B","N"])); q = q[q.A>0]; r = (q.B+q.N)/q.A
print("A vs B+N after fix: n", len(q), "| within1%", round(((r-1).abs()<.01).mean(),3), "| within5%", round(((r-1).abs()<.05).mean(),3))
print(p.groupby(["sector","pos"]).size().unstack())
print("flow_flag shares:\n", p.flow_flag.value_counts(normalize=True).round(4))
print("break share of stock obs:", round(p.loc[p.stock.notna(),"is_break"].mean(),4))
print("core reporters:", int(rr.core.sum()), "| all reporters:", len(rr))
p.drop(columns=["lag_gap"]).to_parquet(out / "hbcc_v2_long.parquet", index=False)
w.to_parquet(out / "hbcc_v2_wedge.parquet", index=False)
print("saved")

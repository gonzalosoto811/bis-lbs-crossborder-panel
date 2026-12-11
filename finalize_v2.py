import sys, pathlib, numpy as np, pandas as pd
inp, out = sys.argv[1], pathlib.Path(sys.argv[2])
p = pd.read_parquet(inp)
lag = p["lag_stock"]
p["flow_tier"] = np.select([p.flow.isna(), lag>=100, lag>=10, lag>=1],
                           ["none","A_ge100m","B_10_100m","C_1_10m"], default="D_lt1m_or_no_lag")
p["flow_extreme"] = (p.flow_rate.abs()>1) & (lag>=1)
p["core_panel"] = p.core_reporter & ~p.rep_aggregate & ~p.cp_aggregate & (p.quarter>="1983-Q4")
p.to_parquet(out / "hbcc_v2_final.parquet", index=False)

dic = {
 "rep":"Reporting country (BIS code); digit-leading codes are aggregates",
 "cp":"Counterparty country (BIS code); digit-leading codes are aggregates",
 "pos":"C = claims, L = liabilities (cross-border, all instruments, all currencies)",
 "sector":"Counterparty sector: A all, B banks, N non-banks",
 "quarter":"Quarter, e.g. 2025-Q4",
 "t":"Quarter index = year*4 + quarter number",
 "stock":"Amounts outstanding, USD millions, end of period",
 "flow":"BIS exchange-rate- and break-adjusted change, USD millions",
 "status":"BIS observation status (A normal, B break)",
 "pre_break":"BIS pre-break observation for break quarters",
 "is_break":"True if status is B",
 "lag_stock":"Previous-quarter stock if consecutive quarter, else missing",
 "flow_rate":"flow / lag_stock",
 "flow_flag":"First-pass flow flag from build_v2 (superseded by flow_tier)",
 "flow_tier":"Reliability tier by lagged stock: A>=100m, B 10-100m, C 1-10m, D <1m or no lag, none = no flow",
 "flow_extreme":"|flow_rate|>1 with lag_stock>=1m",
 "rep_aggregate":"Reporter code starts with a digit (aggregate)",
 "cp_aggregate":"Counterparty code starts with a digit (aggregate)",
 "core_reporter":"Reporter present from 1983-Q4 to last quarter, not an aggregate",
 "core_panel":"Core reporter, non-aggregate rep and cp, quarter>=1983-Q4",
}
pd.Series(dic, name="description").rename_axis("column").to_csv(out / "hbcc_v2_dictionary.csv")

print("rows:", len(p), "| core_panel rows:", int(p.core_panel.sum()))
print("series (rep,cp,pos,sector): all", p.groupby(["rep","cp","pos","sector"]).ngroups,
      "| core", p[p.core_panel].groupby(["rep","cp","pos","sector"]).ngroups)
print(p[p.core_panel].flow_tier.value_counts(normalize=True).round(3))
print("flow_extreme share (core, with flow):", round(p[p.core_panel & p.flow.notna()].flow_extreme.mean(),4))

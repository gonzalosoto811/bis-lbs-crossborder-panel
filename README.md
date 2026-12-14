# Cross-Border Banking Panel (BIS Locational Banking Statistics)

![status](https://img.shields.io/badge/status-v2%20final-brightgreen)
![source](https://img.shields.io/badge/source-BIS%20LBS-blue)
![format](https://img.shields.io/badge/format-parquet-orange)
![frequency](https://img.shields.io/badge/frequency-quarterly-lightgrey)

A bilateral, quarterly panel of cross-border bank claims and liabilities built from the BIS Locational Banking Statistics (LBS) bulk download. The design priority is **reliability first, coverage second**: nothing is imputed, nothing is silently dropped, and every questionable observation carries a flag so users can choose their own cut.

> [!NOTE]
> This repository contains the build code, the audit and the final panel in the `data` folder (parquet, with its dictionary and reporter list). The raw BIS zip is not stored here because of its size. Run the build below against the BIS bulk download to regenerate the panel.

## Summary in charts

All charts use figures from the audit tables below. Charts marked v1 or v2 refer to the extraction version described in the test log.

### What the panel contains

1.99 million stock and flow records across 23,410 series. Sector A (all sectors) and sector N (non-banks) carry most of the data. Sector B (banks) is sparse.

```mermaid
pie showData title Records by counterparty sector (v2, claims + liabilities)
    "A: all sectors" : 1015477
    "N: non-banks" : 883991
    "B: banks" : 91880
```

### Reporting countries over time

The number of reporting countries (aggregate 5A excluded) grew from 15 in 1977 to 47 by 2016. Curacao left after 2017-Q2 and Russia after 2021-Q4. Entry is staggered, so raw growth in observations partly reflects new reporters joining. Values are counts at the end of each listed year; x-axis years are not evenly spaced.

```mermaid
xychart-beta
    title "Active reporting countries (excluding 5A)"
    x-axis ["1977", "1983", "1997", "2000", "2001", "2002", "2003", "2005", "2007", "2008", "2009", "2010", "2015", "2016", "2017", "2022"]
    y-axis "Countries" 0 --> 50
    line [15, 23, 25, 27, 31, 35, 38, 39, 40, 41, 42, 44, 46, 47, 47, 46]
```

### Share of observations from core reporters

The 23 core reporters supplied about 80% of stock observations through the 1990s but only about 60% since 2010. Use the `core_panel` flag for time-series work.

```mermaid
xychart-beta
    title "Core reporters, share of stock observations (%)"
    x-axis ["1970s", "1980s", "1990s", "2000s", "2010s", "2020s"]
    y-axis "Share (%)" 0 --> 100
    bar [78, 81, 82, 66, 60, 60]
```

### Effect of fixing the duplicate keys

Filtering on `L_CURR_TYPE = A` removed 82,859 duplicated key groups. After the fix, sectors B plus N add up to sector A far more often.

```mermaid
xychart-beta
    title "Sector A vs B+N: share of rows that add up (%)"
    x-axis ["v1 within 1%", "v2 within 1%", "v1 within 5%", "v2 within 5%"]
    y-axis "Share of rows (%)" 0 --> 100
    bar [66.3, 82.8, 69.9, 92.8]
```

### Flow reliability

In the core panel, 69.7% of flows sit in tiers A and B (lagged stock of at least USD 10 million), and extreme flows are 3.53% of those with a flow.

```mermaid
pie showData title Core panel: flow tier shares (%)
    "A: lag stock >= 100m" : 45.2
    "B: 10-100m" : 24.5
    "C: 1-10m" : 21.0
    "D: under 1m or no lag" : 9.0
    "No flow" : 0.2
```

Raising the lagged-stock threshold lowers the share of flows for which a rate can be computed but also lowers the share of extreme rates. This is why the panel uses tiers instead of a single cutoff.

```mermaid
xychart-beta
    title "Usable flow rates and extreme share by lag threshold (%)"
    x-axis ["USD 1m", "USD 10m", "USD 50m", "USD 100m", "USD 500m"]
    y-axis "Share (%)" 0 --> 100
    bar [89.7, 69.9, 54.0, 47.0, 30.8]
    line [3.73, 2.36, 1.51, 1.20, 0.55]
```

Bars show the share of flow observations with a lagged stock at or above the threshold. The line shows the share of those with an absolute flow rate above 100%.

## How to cite

Hernandez Soto, G. (2026). Cross-Border Banking Panel from the BIS Locational Banking Statistics [Data set]. Harvard Dataverse. https://doi.org/10.7910/DVN/2EG8SW

ORCID https://orcid.org/0000-0002-8718-2649

## Source and provenance

| Item | Value |
|---|---|
| Source | BIS Locational Banking Statistics, bulk flat CSV (`WS_LBS_D_PUB`) |
| Raw file | `WS_LBS_D_PUB_csv_flat.zip` (83.14 MB) |
| SHA-256 | Not recorded in this copy. Compute with `Get-FileHash -Algorithm SHA256` on your download |
| Rows in raw file | 36,988,223 |
| Last quarter in data | 2025-Q4 |
| Build date | 2026-12-11 |
| Units | USD millions (BIS `UNIT_MEASURE=USD`, `UNIT_MULT=6`), end-of-period |

The exact BIS release or vintage identifier was not recorded at download time.

## Construction pipeline

1. **Stream the zip** in 1,000,000-row chunks and keep only rows matching all of the following filters. Codes are parsed from the `CODE: label` fields.

| Dimension | Kept | Meaning |
|---|---|---|
| `L_POS_TYPE` | `N` | Cross-border positions |
| `L_PARENT_CTY` | `5J` | All parent countries |
| `L_REP_BANK_TYPE` | `A` | All reporting banks |
| `L_DENOM` | `TO1` | All currencies (denomination) |
| `L_INSTR` | `A` | All instruments |
| `L_CURR_TYPE` | `A` | All currencies of the reporting country (= D+F+U) |
| `L_CP_SECTOR` | `A`, `B`, `N` | All sectors, banks, non-banks |
| `L_MEASURE` | `S`, `F` | Stocks and BIS-published flows |
| `L_POSITION` | `C`, `L` | Claims and liabilities |

2. **Validate rows.** Keep `TIME_PERIOD` matching `YYYY-Q[1-4]` and a non-missing numeric value.
3. **Assert key uniqueness** on (reporter, counterparty, position, sector, measure, quarter). The build aborts and writes `dups_remaining.csv` if any duplicate remains. The v2 build printed 0.
4. **Merge** stocks and flows on (reporter, counterparty, position, sector, quarter) with an outer join, so flow-only and stock-only records are retained.
5. **Compute lagged stock** within each series, valid only if the previous record is exactly one quarter earlier. `flow_rate = flow / lag_stock`.
6. **Attach flags** (breaks, aggregates, core reporter, flow tier, extreme flow). See below.
7. **Build the wedge table** from claims of reporter r on counterparty c against liabilities reported by c toward r, for sectors A and N, keeping pairs where both are positive. `wedge_log = log(claims / mirror_liab)`.

Row accounting for v2: 3,967,042 stock and flow rows passed the filters. They merge into 1,991,348 records, split as below.

| Sector | Claims (C) | Liabilities (L) |
|---|---:|---:|
| A (all sectors) | 470,569 | 544,908 |
| B (banks) | 45,171 | 46,709 |
| N (non-banks) | 406,266 | 477,725 |

## Schema and flags

| Column | Description |
|---|---|
| `rep`, `cp` | Reporting and counterparty country (BIS codes). Codes starting with a digit are treated as aggregates |
| `pos` | `C` claims, `L` liabilities |
| `sector` | `A`, `B`, `N` |
| `quarter`, `t` | `YYYY-Qn` and an integer index (`year*4 + quarter`) |
| `stock` | Amount outstanding, USD millions |
| `flow` | BIS-published flow (as published; adjusted for exchange-rate and series-break effects) |
| `status`, `is_break`, `pre_break` | BIS observation status, break indicator, BIS pre-break observation value |
| `lag_stock`, `flow_rate` | Previous-quarter stock (consecutive quarters only) and flow scaled by it |
| `flow_tier` | `A_ge100m`, `B_10_100m`, `C_1_10m`, `D_lt1m_or_no_lag`, `none` |
| `flow_extreme` | `abs(flow_rate) > 1` with `lag_stock >= 1` |
| `rep_aggregate`, `cp_aggregate` | Digit-leading code heuristic |
| `core_reporter` | Non-aggregate reporter present from 1983-Q4 through the last quarter (23 reporters) |
| `core_panel` | Core reporter, non-aggregate `rep` and `cp`, quarter >= 1983-Q4 |

The `flow_flag` column is a first-pass flag kept for traceability and is superseded by `flow_tier` and `flow_extreme`.

## Audit

### Headline figures (v2 final)

| Metric | Value |
|---|---:|
| Records | 1,991,348 |
| Series (reporter, counterparty, position, sector) | 23,410 |
| Core-panel records | 1,198,722 |
| Core-panel series | 13,343 |
| Reporters (incl. aggregate `5A`) | 49 |
| Core reporters | 23 |
| Duplicate keys remaining | 0 |
| Stock observations flagged as breaks | 6.27% |
| Flow observations with no valid lag | 2.6% |
| Flow observations with lagged stock under USD 100m | 50.4% |
| Extreme flows, core panel, with flow | 3.53% |

Flow tiers in the core panel: A 45.2%, B 24.5%, C 21.0%, D 9.0%, none 0.2%.

### Test log

v1 means the earlier extraction that still contained duplicate keys. v2 means the final build.

| # | Test | Data | Result | Consequence |
|---|---|---|---|---|
| 1 | Duplicate keys | v1 | 188,903 rows in duplicated keys, 82,859 groups, 79,998 with differing values. All in sector A. Differing column: `L_CURR_TYPE` (`A` vs `U`) in 100% of groups | Filter `L_CURR_TYPE = A`. Uniqueness assertion added |
| 2 | Duplicates after fix | v2 | 0 remaining | Pass |
| 3 | Sector additivity, A vs B+N | v1 | n = 80,052, within 1%: 66.3%, within 5%: 69.9%, median ratio 1.0 | Superseded by test 4 |
| 4 | Sector additivity, A vs B+N | v2 | n = 90,093, within 1%: 82.8%, within 5%: 92.8% | N retained. Test covers only rows where A, B and N are all present |
| 5 | Mirror gap, claims vs liabilities | v1 | Sector A: 74,999 matched pair-quarters, median log gap 0.247, 19% within 25%. Sector N: 60,419 matched, median log gap 0.742, 8.1% within 25%. Detailed sectors: zero matches | Mirror data are not substitutes for claims |
| 6 | Mirror-based scaling | v1 | Pair mean explains 65.7% of gap variance. Leave-one-out scaling gets 27.8% within 25%. Only 27,147 of 469,267 mirror-only rows (5.8%) belong to calibratable pairs | No imputation of claims from mirrors |
| 7 | Flow vs stock change | v1 | 437,651 observations. Sign agreement 0.89, median absolute difference 1.6% of lagged stock, correlation -0.186 | Raw flows kept. Correlation is outlier-sensitive and was not investigated further |
| 8 | Flow availability | v1 | 99.3-99.4% of stock observations have a flow (sectors A and N, claims and liabilities) | Flows retained as levels |
| 9 | Flow sanity | v1 | 970,261 observations (all sectors). 57,072 with flow above 100% of lagged stock. 2,795 with stock change above 50% but flow below 5% (breaks and FX jumps the flows remove). 1,628 with stock change below 5% but flow above 50% | Flags added, not deletions |
| 10 | Flow usability by threshold | v2 | Usable share (extreme share among usable): USD 1m 89.7% (3.73%), 10m 69.9% (2.36%), 50m 54.0% (1.51%), 100m 47.0% (1.20%), 500m 30.8% (0.55%) | Tiered reliability rather than a single cutoff |
| 11 | Reporter entry and exit | v1 | 15 country reporters from 1977-Q4, 8 more from 1983-Q4, then staggered entry to 2017. CW exits after 2017-Q2, RU after 2021-Q4 | `core_reporter` and `core_panel` flags |
| 12 | Core share of stock observations by decade | v2 | 1970s 78%, 1980s 81%, 1990s 82%, 2000s 66%, 2010s 60%, 2020s 60% | Raw observation growth partly reflects entry. Use `core_panel` for time-series work |

> [!NOTE]
> Tests 3 and 5-9 were run on the v1 extraction. They have not been rerun on the v2 panel. The duplicate problem was confined to sector A, so those results may shift slightly. The conclusions that depend on them (no mirror imputation, keep flows as flagged levels) are not expected to change, but that is untested.

### What the duplicate problem was

For some sector A series, the BIS file carries two rows per quarter: one with `L_CURR_TYPE = A` (all currencies, equal to D+F+U) and one with `U` (unclassified currency). The v1 pipeline kept whichever came first. In the inspected example the `U` row held 0.0 while the `A` row held 78,067, so v1 contained wrong values for the affected series. Of the duplicated rows in the diagnostic subset (claims, stocks, sector A), 28,320 of 48,302 belonged to the `5A` aggregate.

## Known limitations

- **No imputation.** Missing data stay missing. Sector B is sparse (about 45,000 rows per position), so B is not suitable for broad coverage.
- **Aggregate detection is a heuristic.** Codes starting with a digit are treated as aggregates. This was not checked against the full BIS code list.
- **Flow tier thresholds (USD 1m, 10m, 100m) are analyst-chosen** and were not benchmarked against an external standard.
- **Breaks are flagged, not adjusted.** 6.27% of stock observations are breaks. `pre_break` is provided so users can chain-link, but no linking has been applied. The aggregate `5A` carries 64,720 break-flagged records because composition changes when reporters join or leave.
- **Flows are used as published by BIS.** They were not recomputed. Test 7 shows reasonable but imperfect agreement with stock changes.
- **Locational (residence-based) data only.** Nationality-based consolidated statistics are not included.
- **Reporter-side only.** Mirror data are provided as a wedge table for diagnostics, not as a substitute for missing claims.
- **Panel composition changes over time.** Use `core_panel` for consistent time series, and the full set with entry flags for maximum coverage.

## Reproduce

Requires Python with `pandas`, `numpy`, and `pyarrow`.

```powershell
python build_v2.py <raw_dir> <build_dir>
python finalize_v2.py <build_dir>\hbcc_v2_long.parquet <build_dir>
```

The extraction pass reads the full 83 MB zip and takes a few minutes. The finalize step runs in seconds.

## Changelog

| Version | Change |
|---|---|
| v1 | Initial extraction. Duplicate sector A keys resolved arbitrarily |
| v2 | Added `L_CURR_TYPE = A` filter, uniqueness assertion, sectors B and N, break fields, flow tiers, core-panel flags, wedge table, dictionary |

## Planned, not built

Consolidated banking statistics (nationality) layer, global liquidity indicators, and policy and macro covariates.

## Attribution, terms of use and disclaimer

**Source.** The data in this project are derived from the Locational Banking Statistics of the Bank for International Settlements (BIS), published through the BIS Data Portal. Source: Bank for International Settlements.

**Terms of use.** The BIS statistics are subject to the [BIS terms of permitted use](https://data.bis.org/help/legal). Anyone reusing this derived data must cite the BIS as the source of the statistics, must not imply endorsement by or affiliation with the BIS, and must not charge additional fees for the BIS statistics themselves. The BIS may change its terms at any time, and users are responsible for checking the current version.

**Independent derivative work.** This is an independent research dataset. It was not produced, reviewed or endorsed by the BIS. Filtering, merging, flags, flow tiers and derived variables (for example `flow_rate`, `wedge_log` and `core_panel`) are the author's constructions and are not BIS statistics. Values may differ from official BIS series because of the processing described above.

**No warranty.** The data and code are provided as is, without warranty of any kind. The BIS does not guarantee the accuracy, completeness or fitness for any purpose of its statistics, and the author gives no such guarantee for the derived panel either. Nothing here is investment advice. Verify against the official BIS Data Portal before relying on any figure.

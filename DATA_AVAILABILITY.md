# Data and code availability

Paper. Lender Shocks and Periphery Credit in Cross-Border Bank Funding Networks.

## Source data

The paper uses the BIS Locational Banking Statistics (dataset WS_LBS_D_PUB), published openly through the BIS Data Portal at https://data.bis.org. The sample runs from 1978-Q1 to 2025-Q4. The statistics are subject to the BIS terms of permitted use (https://data.bis.org/help/legal), and the Bank for International Settlements is the source of the underlying statistics.

## What is public

This repository contains the code that builds the bilateral, quarterly panel of cross-border bank claims and liabilities from the BIS bulk download, together with the schema, the observation flags and the audit of the build. Running `build_v2.py` and `finalize_v2.py` on the BIS bulk download regenerates the panel. The final panel (parquet), its dictionary and the reporter list are in the `data` folder, with SHA-256 checksums. The same files are archived at Harvard Dataverse (https://doi.org/10.7910/DVN/2EG8SW). The raw BIS download is not stored in the repository because of its size.

## Disclaimer

The derived panel is an independent research dataset. It was not produced, reviewed or endorsed by the BIS, and the filtering, merging, flags and derived variables are the author's constructions.

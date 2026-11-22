# 03 — CSV file inventory

The CSVs are level-wise records from Schedule 25.0. Row counts exclude the header. Counts were read from the extracted files. Keys were treated as strings to preserve zero padding.

| CSV | Rows | Columns | Survey content | Grain | Role/relationships |
|---|---:|---:|---|---|---|
| `hhscsL1.csv` | 139,732 | 41 | Blocks 1, 2, 5: identifiers, survey status/date, household roster summary, social group/type, insurance premium and consumption | Household | Base household record; household key unique in this file |
| `hhscsL2.csv` | 651,732 | 39 | Blocks 3A/3B: household member demographics, education, illness/hospitalisation and health cover | Person | Many rows per household; `b3c1` person serial |
| `hhscsL3.csv` | 3,936 | 34 | Block 4: deceased household members, medical attention, hospitalisation and reason for not hospitalising before death | Deceased person | Household key + `b4c1`; deceased serials start at 91 |
| `hhscsL4.csv` | 121,584 | 63 | Blocks 6–7: hospitalisation episodes, provider, reason for not using public hospital, costs, financing and place | Hospitalisation episode | `b6i1` episode serial; `b6i2` person reference |
| `hhscsL5.csv` | 96,277 | 58 | Blocks 8–9: ailment spells, treatment, non-use reasons, costs, financing and place | Ailment spell | `b8i1` spell serial; `b8i2` person reference |
| `hhscsL6.csv` | 167,051 | 30 | Block 10: vaccination type/source and expenditure | Vaccination event | `b10i1` event serial; `b10i2` person reference |
| `hhscsL7.csv` | 37,557 | 36 | Block 11: pregnancy and ante-/post-natal care, delivery place and costs | Pregnancy/maternal-care event | `b11c1` member reference + `b11c3` pregnancy serial |

## Linkage and validation

The official common household key is `rnd, sch, fsu, samp, sec, st, nssreg, dist, strm, sstrm, subrnd, sro, suno, sd, sss, hhd`. Use the full tuple; do not use only `fsu` or `hhd`. L1 has 139,732 distinct household keys and no duplicate household keys. L2 adds person serial `b3c1`; L4–L7 are one-to-many event tables and must be summarized before being joined to household rows to avoid multiplying households.

Observed cross-file check: 857 distinct L2 household keys do not occur in L1; 627 distinct L4 keys and 366 distinct L6 keys also do not occur in L1. L3, L5 and L7 keys were all found in L1. These exact source records should be investigated before any joins or analysis; no records were removed. At least one repeated-event table (L7) requires the composite event key, not just its pregnancy serial: `(household key, b11c1, b11c3)` is unique in the scan.

For geography, use `st == "27"` and `sec == "1"` for Maharashtra rural households, as documented. L1 contains 5,842 such records and 5,309 Maharashtra urban records. These are sample records, not population totals. Maharashtra rural district codes present are `01`–`21` and `24`–`36` (34 distinct codes); use the official NSS district crosswalk for names and confirm district-code vintage before relabeling.

Full header/variable descriptions, levels and official byte/layout metadata are in [04_VARIABLE_INVENTORY.csv](04_VARIABLE_INVENTORY.csv).

The generated variable inventory contains 301 field rows; it matches all 301 CSV header fields across the seven levels. Extracted CSV lengths and CRCs match the CSV ZIP members.

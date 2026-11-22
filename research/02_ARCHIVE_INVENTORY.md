# 02 — Archive inventory

All six original ZIP files were hashed and listed without extraction or modification. SHA-256 covers each complete archive.

| Archive | Compressed bytes | SHA-256 | Members (uncompressed bytes) |
|---|---:|---|---|
| `CSV_data_household_social_consumption_heaith_Jan_Dec25.zip` | 16,241,961 | `ee86814cb807017d042f4f649654d7cd485ea3c49d1ca5838571036b1930b68a` | hhscsL1.csv: 18,490,115<br>hhscsL2.csv: 74,495,248<br>hhscsL3.csv: 375,697<br>hhscsL4.csv: 21,265,608<br>hhscsL5.csv: 14,869,948<br>hhscsL6.csv: 14,927,252<br>hhscsL7.csv: 4,035,627 |
| `JSON_data_household_social_consumption_heaith_Jan_Dec25.zip` | 23,584,912 | `1aad39a1f36f34f774bd3b404bbfb2b258f661c8d627c1331a2e88e2874aab85` | hhscsL1.json: 66,825,472<br>hhscsL2.json: 290,061,736<br>hhscsL3.json: 1,546,087<br>hhscsL4.json: 89,018,842<br>hhscsL5.json: 64,138,183<br>hhscsL6.json: 58,807,855<br>hhscsL7.json: 16,270,406 |
| `SAS_data_household_social_consumption_heaith_Jan_Dec25.zip` | 19,064,399 | `92d378cc9118786dbaede282e5d52fbd5f18e9657d58df96e9b287348541410f` | hhscsL1.xpt: 23,481,520<br>hhscsL2.xpt: 130,352,640<br>hhscsL3.xpt: 442,480<br>hhscsL4.xpt: 32,472,560<br>hhscsL5.xpt: 21,286,160<br>hhscsL6.xpt: 18,213,520<br>hhscsL7.xpt: 4,775,520 |
| `SPSS_data_household_social_consumption_heaith_Jan_Dec25.zip` | 31,844,495 | `5693cba98a6cf1dc7e04d8e246bf1ba7cabf7279f3df74413255e6759dc3f1f2` | hhscsL1.sav: 42,803,560<br>hhscsL2.sav: 134,716,451<br>hhscsL3.sav: 926,427<br>hhscsL4.sav: 48,848,835<br>hhscsL5.sav: 36,488,147<br>hhscsL6.sav: 37,075,663<br>hhscsL7.sav: 9,903,587 |
| `STATA_data_household_social_consumption_heaith_Jan_Dec25 (1).zip` | 18,949,625 | `ed49523f47ab5775a5098f0ea97eda25b9648dca932cb4549670fdd14b8498b0` | hhscsL1.dta: 23,484,779<br>hhscsL2.dta: 130,357,282<br>hhscsL3.dta: 445,203<br>hhscsL4.dta: 32,481,372<br>hhscsL5.dta: 21,293,589<br>hhscsL6.dta: 18,216,795<br>hhscsL7.dta: 4,778,810 |
| `STATA_data_household_social_consumption_heaith_Jan_Dec25.zip` | 18,949,625 | `ed49523f47ab5775a5098f0ea97eda25b9648dca932cb4549670fdd14b8498b0` | hhscsL1.dta: 23,484,779<br>hhscsL2.dta: 130,357,282<br>hhscsL3.dta: 445,203<br>hhscsL4.dta: 32,481,372<br>hhscsL5.dta: 21,293,589<br>hhscsL6.dta: 18,216,795<br>hhscsL7.dta: 4,778,810 |

## Duplicate comparison

The two STATA archives (`STATA_data_household_social_consumption_heaith_Jan_Dec25.zip` and `STATA_data_household_social_consumption_heaith_Jan_Dec25 (1).zip`) have the same SHA-256 (`ed49523f47ab5775a5098f0ea97eda25b9648dca932cb4549670fdd14b8498b0`). Their seven data members also match by filename, uncompressed byte length, and ZIP CRC. This confirms the archives are identical byte-for-byte; keep both originals unless the owner later decides otherwise.

The CSV ZIP contains seven `.csv` members whose names and uncompressed sizes match the already extracted files. The JSON/SAS/SPSS/STATA archives each contain corresponding L1–L7 records. The seven extracted CSV member CRC values were checked against their ZIP metadata.

## Notes

Archive sizes can differ substantially by format; all formats are representations of the same seven survey levels and should not be concatenated. SHA-256 is a stronger file identity check than displayed size alone.

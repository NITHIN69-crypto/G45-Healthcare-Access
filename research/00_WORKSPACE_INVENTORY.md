# 00 — Workspace inventory

**Audit date:** 2026-11-22  
**Scope:** `C:\Projects\G45-Healthcare-Access` only. Read-only inspection of source data and documentation. Seven requested reports written under `research/`; raw files were not modified.

## Structure observed

- `artifacts/` — present
- `backend/` — present
- `data/` — present
- `data/documentation/` — present
- `data/raw/` — present
- `data/raw/archives/` — present
- `data/raw/extracted/` — present
- `data/interim/` — present
- `data/processed/` — present
- `frontend/` — present
- `ml_engine/` — present
- `reports/` — present
- `research/` — present
- `tests/` — present

The project has the top-level application/research folders expected by the master instruction. `data/documentation/` and `data/raw/{archives,extracted}/` are populated. `data/interim/`, `data/processed/`, and the code folders currently have no files. The root currently has no `README.md` or `.gitignore`. Existing Python/configuration/dependency files: none found. No files were found outside the listed documentation and source archive/CSV files before this audit.

## Documentation found

- `data\documentation\CODEs_for_Blocks_of_Schpt25pt0.xlsx` (36,128 bytes)
- `data\documentation\Datalayout_250_80R.xlsx` (45,338 bytes)
- `data\documentation\Instruction manual_Vol I_80R.pdf` (2,955,184 bytes)
- `data\documentation\Note_for_data_user.pdf` (112,089 bytes)
- `data\documentation\README_HEALTH_25pt0.docx` (25,150 bytes)
- `data\documentation\SampleDesign_EstimationProcedure_Health.pdf` (383,039 bytes)
- `data\documentation\Schedule_ 0pt0_NSS80.pdf` (245,734 bytes)
- `data\documentation\Schedule_25pt0_80R.pdf` (603,875 bytes)

## Archives and extracted files

- Six ZIP archives: one each of CSV, JSON, SAS, SPSS, and two STATA archives. See [02_ARCHIVE_INVENTORY.md](02_ARCHIVE_INVENTORY.md) for checksums and members.
- Seven extracted CSVs `hhscsL1.csv` through `hhscsL7.csv` in `data/raw/extracted/CSV_data_household_social_consumption_heaith_Jan_Dec25/`. Actual `.csv` extensions verified.
- CSV row totals: L1 139,732; L2 651,732; L3 3,936; L4 121,584; L5 96,277; L6 167,051; L7 37,557 (header excluded).

## Audit notes

- The two STATA ZIPs are byte-identical by SHA-256 and their archive member names, lengths, and CRC values match.
- No dependency installation, data merge, preprocessing, or modeling was performed.
- The ZIP archive CRCs for the seven extracted CSV files match the files at their extracted paths (checked during audit).

# Migration Handover — Salesforce Regional Data Cleansing (ChatGPTWorkSpace)

| Item | Value |
|---|---|
| Repository | `salvianwork/ChatGPTWorkSpace` |
| Working branch (all cleansing work) | `cleansing/service-territory-review-2026-10-29` (last commit `ae77115`, 2026-11-09) |
| `main` branch | Raw inputs only (4 CSV + master xlsx). No cleansing work. |
| Data snapshot | Salesforce export of **29 Oct 2026** |
| Status of client review | **Not started.** All Tim Daikin decision columns are empty (confirmed by owner). |
| Salesforce changes made so far | **None.** Everything is a proposal only. |
| Document prepared | 17 Dec 2026 (§11 guide + lookup tool added later the same day). |
| New analyst / AI model? | **Read §11 first**, then run `python cleansing/tools/lookup_id.py <ID>`. |

> Legend used in this document
> - ✅ **Verified** — checked directly against the files/data.
> - 🔶 **Assumption / opinion** — my interpretation or recommendation, not proven.
> - Priority tags: 🔴 **CRITICAL** · 🟠 **IMPORTANT** · ⚪ **LESS IMPORTANT / reference only**

---

## 1. Goal in one paragraph

Clean the Salesforce regional objects (Provinsi → Kota/Kabupaten → Kecamatan → Kelurahan) so they match the master file `Service Territory MASTER FIX.xlsx`. For every Salesforce record the work decides: **keep**, **rename / fix parent (same ID)**, **merge as duplicate**, **needs manual decision**, or (for master locations with no record) **create new**. The single file the client (Tim Daikin) reviews is **`Daikin_Cleansing_Data_Regional.xlsx`**.

---

## 2. ⭐ The one file that matters (FINAL RESULT LOCATION)

```
branch : cleansing/service-territory-review-2026-10-29
path   : cleansing/client_review/Mandatory for Client/Daikin_Cleansing_Data_Regional.xlsx   (≈18 MB)
```

🔴 **This is the source of truth for the client review.** Everything else in the repo either produced it or is an older/alternative presentation.

### Where the next outputs should go (🔶 recommendation — nothing exists yet)

| Stage | Proposed location | Content |
|---|---|---|
| Client-filled workbook (returned by Tim Daikin) | `cleansing/client_review/Returned from Client/Daikin_Cleansing_Data_Regional_<YYYY-MM-DD>_FILLED.xlsx` | Never overwrite the original — keep the blank version for diffing. |
| Salesforce upload files (Data Loader) | `cleansing/final_upload/<NN>_<Object>_<action>.csv` | Only `Id` + changed fields. See §8 for order. |
| Execution log / Data Loader success & error files | `cleansing/final_upload/logs/` | Keep for audit/rollback. |
| Rollback snapshot | `cleansing/final_upload/backup_before_load/` | Fresh export of the 4 objects taken right before loading. |
| Local copy for owner | `C:\Users\PC\Documents\Claude Workspace\` | Owner's preferred workspace (not reachable from the cloud session — copy manually). |

---

## 3. Repository map — what is important vs. less important

### 3.1 Inputs (repo root, both branches)

| File | Priority | What it is | Notes |
|---|---|---|---|
| `Service Territory MASTER FIX.xlsx` | 🔴 | **Master / reference truth.** Sheet `Service Territory` = 83,763 rows of full paths + postal code. Helper sheets `Provinsi`, `KotaKabupaten`, `Kecamatan`, `Kelurahan`, `Kelurahan New` hold XLOOKUP formulas giving the "master ID". | ✅ Master IDs are read from the **cached formula values** (`data_only=True`). The formulas point to *external workbooks*. 🔴 If someone opens & re-saves it without the linked files, the cached IDs can be lost/changed. Freeze a copy. |
| `Provinsi.csv` | 🟠 | 38 records | All valid. |
| `Kota Kabupaten.csv` | 🔴 | 890 records (master: 514) | Contains a user-made `Name Changes` column. ✅ It is **not always correct** (e.g. "Banjar" in Jawa Barat → `Kab. Banjar`, which is actually in Kalimantan Selatan). Do not trust it blindly. |
| `Kecamatan.csv` | 🔴 | 7,828 records (master: 7,277) | |
| `Kelurahan.csv` | 🔴 | 82,550 records (master: 83,759), ~34 MB, cp1252 encoding | Has 3 parent signals: `Kecamatan__c`, direct `Kota_Kabupaten__c`, legacy `Kecamatans__c`, plus free text `Combined__c`. |
| `~$Service Territory MASTER FIX.xlsx` | ⚪ | Excel lock file committed by accident | Safe to delete. |

### 3.2 Client folder — `cleansing/client_review/`

| File | Priority | Notes |
|---|---|---|
| `Mandatory for Client/Daikin_Cleansing_Data_Regional.xlsx` | 🔴 | **THE deliverable.** Details in §4. |
| `Mandatory for Client/Daikin_Ringkasan_dan_Panduan_Review_Terbaru_2_Slide.pdf/.pptx` | 🟠 | 2-slide guide for reviewers. Send together with the workbook. |
| `Mandatory for Client/Daikin_Master_and_Salesforce_Summary_2_Slides.pdf/.pptx` | 🟠 | 2-slide master vs. Salesforce summary (management view). |
| `Mandatory for Client/README.md` | ⚪ | 🔴 **Outdated** — still says to send `01_`/`02_`, does not mention the Daikin file. |
| `Mandatory for Client/01_REVIEW_CLIENT_SEDERHANA.xlsx` | ⚪ | Older "14 group decisions" format. **Superseded** — owner confirmed not in focus. |
| `Mandatory for Client/02_REVIEW_CLIENT_DATA_REGIONAL.xlsx` | ⚪ | Older detailed workbook; the Daikin file was derived from it. **Superseded.** |
| `MAPPING_ID_INVALID_KE_VALID.xlsx` | ⚪ | Old invalid→valid ID map (pre-Daikin). Reference only. |
| `CLIENT_REVIEW_CSV_DAN_PETUNJUK.zip`, `CLIENT_REVIEW_PILIHAN_MAPPING.zip` | ⚪ | Old packaged versions. |
| `README.md`, `PETUNJUK_REVIEW_CLIENT.md`, `KAMUS_ISTILAH.md`, `PENJELASAN_HUBUNGAN_WILAYAH.md`, `RINGKASAN_DATA_CLIENT.csv` | ⚪ | Explanations of terms/hierarchy. `PENJELASAN_HUBUNGAN_WILAYAH.md` is useful for new reviewers. README is outdated (same issue as above). |

### 3.3 Technical pipeline output — `cleansing/output/` and the ZIP

| File | Priority | Notes |
|---|---|---|
| `cleansing/Salesforce_cleansing_CSVs_and_scripts.zip` | 🟠 | Full technical output in folders `00_Start_Here` … `07_Audit`. **Required** as `--pipeline` input for the Daikin post-processing scripts. Most useful files inside: `05_All_Records/*_all_records.csv` (status per record), `04_Master_Targets/Master_target_inventory.csv` (chosen ID per master location), `03_Manual_Review/Review_candidates.csv` (all candidates). 🔴 The ZIP contains **only 3 of the ~30 scripts** — it is not a complete code backup. |
| `cleansing/output/Salesforce_cleansing_review.xlsx` | ⚪ | Technical workbook (English status codes). For the data team, not the client. |
| `cleansing/output/Summary.csv`, `Validation_report.json` | 🟠 | Counts + automated checks (all `true`). Good audit evidence. |
| other `output/*.csv`, `*.md` | ⚪ | Guides, glossary, gap summary. |
| `cleansing/management_summary/` | ⚪ | Older management PDF/PPTX/PNG. |
| `cleansing/README.md`, `CSV_USAGE_GUIDE.md`, `LAPORAN_TINJAUAN.md` | ⚪ | Docs for the technical package. |

### 3.4 Code — `cleansing/scripts/` (~5,100 lines Python) and `cleansing/tests/`

| Group | Files | Priority | Role |
|---|---|---|---|
| **Core engine** | `cleanse.py` | 🔴 | Reads master + 4 CSV, matches every record, picks canonical IDs, writes the technical output. Deterministic. |
| Matching rules | `regional_matching.py`, `regional_aliases.json`, `regional_review.py`, `regional_review_context.py`, `regional_location_text.py`, `regional_rename.py`, `regional_validity.py`, `regional_parent_actions.py`, `regional_id_explanations.py`, `regional_evidence.py` | 🔴 | Candidate/recommendation rules (never assign IDs automatically). |
| Translation / layout | `review_dan_terjemahkan.py`, `output_layout.py`, `regional_client_display.py`, `regional_note_compaction.py` | 🟠 | Translate to Indonesian, folder layout, client wording. |
| **Daikin workbook post-processing** | `update_regional_client_workbook.py`, `reclassify_valid_regions.py`, `daikin_parent_review.py`, `daikin_relation_rows.py`, `finalize_daikin_review.py`, `daikin_qualified_renames.py`, `daikin_review_clarity.py`, `daikin_review_readability.py`, `merge_daikin_changes.py`, `daikin_identity_review.py`, `polish_daikin_workbook.py`, `apply_daikin_wide_review.py`, `kelurahan_wide.py`, `compact_daikin_notes.py` | 🟠 | Edit the **existing** xlsx in place (with a backup), step by step. |
| Slides | `build_daikin_review_slides.py`, `build_master_salesforce_summary.py` | ⚪ | Generate the PDF/PPTX. |
| **Lookup tool (read-only)** | `cleansing/tools/lookup_id.py` | 🔴 | Shows everything about one ID (raw CSV, pipeline, master inventory, candidates, Daikin rows). See §11.2. |
| Tests | `cleansing/tests/test_*.py` (unit), `check_*.py` (workbook checks), `REGIONAL_MATCHING_REVIEW.md` | 🟠 | ✅ `python -m unittest discover -s cleansing/tests` → **156 tests pass**. |
| Deps | `cleansing/requirements.txt` | 🟠 | pandas 2.2.3, openpyxl 3.1.5, xlsxwriter 3.2.9, lxml 6.1.1. |

---

## 4. Inside `Daikin_Cleansing_Data_Regional.xlsx`

### 4.1 Totals (sheet `RINGKASAN`) ✅ reconciles exactly with the CSV record counts

| Object | Master locations | Already correct | Changes to review (unique ID) | New candidates (locations) | Duplicates | Unclear | Of "correct": waiting main-ID |
|---|---|---|---|---|---|---|---|
| Provinsi | 38 | 38 | 0 | 0 | 0 | 0 | 0 |
| Kota/Kabupaten | 514 | 54 | 458 | 2 | 311 | 67 | 0 |
| Kecamatan | 7,277 | 6,081 | 819 | 557 | 330 | 598 | 0 |
| Kelurahan | 83,759 | 47,305 | 16,329 | 19,952 | 5,169 | 13,747 | 1,059 |

Check: correct + changes + duplicates + unclear = Salesforce count (890 / 7,828 / 82,550). ✅ No ID appears in two sheets. ✅ No duplicate chain (every "kept" ID is in VALID or PERUBAHAN).

### 4.2 Sheets — what to do with each

| Sheet | Rows | Priority | Meaning | Reviewer action |
|---|---|---|---|---|
| PETUNJUK, RINGKASAN, KAMUS ISTILAH | – | ⚪ | Instructions, totals, glossary | Read first. |
| VALID PROVINSI / KOTA / KECAMATAN | 38 / 54 / 6,081 | ⚪ | Already matches master | Nothing. Use as reference IDs. |
| VALID KELURAHAN | 47,305 | 🟠 | Matches master. **1,059** rows say "Penetapan ID utama…" = location correct but the main ID must be confirmed | Filter those 1,059, fill the 5 yellow columns. |
| PERUBAHAN KOTA | 458 | 🟠 | All are **name** changes, same ID (e.g. "Kabupaten Bulukumba (Sulawesi Selatan)" → "Kab. Bulukumba") | Mostly safe bulk-approve. |
| PERUBAHAN KECAMATAN | 830 rows / 819 IDs | 🟠 | 764 Parent Kab/Kota fixes + 66 name fixes. 11 IDs have both rows (separate decisions). | See §6.3 for the name rows. |
| PERUBAHAN KELURAHAN | 16,329 (1 row per ID, 43 cols) | 🔴 | Up to 3 independent sections: Parent Kecamatan, direct Kab/Kota, Name. 3,044 sections are "Lokasi dan ID usulan perlu dikonfirmasi" | Decide **per section**; approving one does not approve the others. |
| CALON DATA BARU | 20,511 | 🔴 | Master locations with no usable Salesforce record | **Do not insert blindly** — see §6.2. |
| DATA DUPLIKAT | 5,810 | 🔴 | Merge proposals. Status types: "pemeriksaan sebelumnya" (3,105, deterministic), "variasi nama" (2,088), "nama dan lokasi sama" (431), "Dugaan duplikat — konfirmasi ejaan" (186, one-letter typo → highest risk) | Confirm target ID, then re-point children before deactivating. |
| DATA BELUM JELAS | 14,412 | 🔴 | No safe automatic answer. Biggest groups: "Lokasi dari teks" 7,884; unknown parent 2,130; kecamatan-city conflict 1,695 | Manual decision; alternatives in PILIHAN MAPPING. |
| PILIHAN MAPPING | 55,974 | 🟠 | All alternative candidates per unclear record (ranked) | Look-up only. |

Yellow columns = to be filled by Tim Daikin (Keputusan, Nilai/Id Final, Lokasi Final, Catatan, PIC, Tanggal). Red cells = mandatory field missing.

---

## 5. How a record ends up where it is (logic summary)

1. **Match inside the parent** (`cleanse.py`): exact name → normalized name (case/space/punctuation removed, `Kabupaten`→`Kab`, prefixes `Kec/Kel/Desa` removed). Same name in a different parent never matches.
2. **Parent recovery** when the lookup ID is broken: province text, unique city text, legacy `Kecamatans__c`, city + kecamatan text. Recovered parents are always flagged for review.
3. **Kelurahan conflict**: if the kecamatan's city ≠ the direct `Kota_Kabupaten__c`, the record is blocked → DATA BELUM JELAS.
4. **Choose one ID per master location**: master-sheet ID (only if its whole hierarchy verifies) → else the single record with the exact name → else the single matching record (rename needed).
5. **Classify**: chosen ID with name/parent diff → PERUBAHAN; another ID at same location → DUPLIKAT; no record → CALON DATA BARU; unmatched/conflict → DATA BELUM JELAS.
6. **Recommendations** (never auto-applied): exact → registered alias (`Tangsel`, `jakbar` only) → city core name → text similarity (max 3, conflicting Utara/Selatan words rejected) → cross-level findings (never get an ID) → full 4-level `Combined__c` text match.
7. **Daikin post-processing** adds: same-ID renames for comma names ("Kandis, Ogan Ilir" → "Kandis"), extra duplicate proposals (name variation / one-letter typo), Parent fixes split per relation, removed the wrong "Madura → Madiun" guess.

---

## 6. 🔴 Concerns — read before approving or loading anything

### 6.1 Data-structure issues found in Salesforce
- **Shared Kecamatan records across cities** ✅: in 2,980 Kecamatan records, the Kelurahan children point to more than one direct city (37,012 Kelurahan involved). Example ✅: Kecamatan `Tompobulu` `a1pJ40000008Y5aIAE` (Kab. Bantaeng) is used by Kelurahan from **Bantaeng, Gowa and Maros**, while the master has 3 separate Tompobulu. 🔶 Some of these are a wrong direct-city link rather than a shared kecamatan — must be checked per case. This is the main cause of DATA BELUM JELAS.
- **Duplicate Kota/Kabupaten records** (old style "Kabupaten X (Provinsi)" vs new "Kab. X"): 311 proposals. Children must be re-pointed first.
- **`Name Changes` column in `Kota Kabupaten.csv` is unreliable** (Banjar example above).

### 6.2 Workbook issues (pipeline weaknesses)
- 🔴 **CALON DATA BARU can create duplicates.** ✅ Example: "Pucak (Kab. Maros | Tompobulu)" shows "Jumlah Data Lama Yang Cocok = 0", but record `a1nJ4000000KfOXIA0` (Pucak) already exists (it is in DATA BELUM JELAS because its parent is wrong). Same for other kelurahan under shared kecamatan. **Rule: before inserting any new Kelurahan, search DATA BELUM JELAS / PILIHAN MAPPING for the same name + location.**
- 🟠 **Kab. Kupang** is a new candidate, but 2 records ("Kupang", "Kupang Nusa Tenggara Timur") both point to Kota Kupang. 🔶 One may actually be Kab. Kupang — check its Kecamatan children first.
- 🟠 **Missing ID ≠ error.** Empty "Rekomendasi ID" usually means the correct parent record does not exist yet (e.g. Tompobulu Maros). Create the parent first, then the child gets its ID.
- 🟠 **"Lokasi dari teks" (7,884)** relies only on the free text `Combined__c`. Sample-check before bulk approval.
- 🟠 **Name-change rows that look unchanged**: in PERUBAHAN KECAMATAN the 66 "Nama" rows all differ, but 49 are only upper/lower-case (`PUJUT`→`Pujut`), 6 are spacing (`Bojonggede`→`Bojong Gede`), 11 remove a comma suffix. Compare **Nilai Sekarang vs Nilai Usulan**, not Nama Data. Some follow the master's odd casing (`Muko-Muko`→`Muko-muko`); 🔶 spacing rows should be checked against an official source.
- 🟠 One-letter-typo duplicates (186) are the riskiest merges.

### 6.3 Technical / reproducibility risks
- 🔴 **No single build command for the Daikin workbook.** The ~14 post-processing scripts modify the committed xlsx in place, in a historic order (only recoverable from git log, §9), need the extracted ZIP as `--pipeline`, and some hard-code sheet numbers and IDs (e.g. Madura `a1oJ40000009JPKIA2`). Regenerating from new data is **not** a one-click job.
- 🔴 **Do not re-run the scripts on the workbook after Tim Daikin starts filling it** — later steps assume empty decision columns (some refuse, some skip rows).
- 🟠 Master ID depends on cached external-link formulas (see §3.1).
- 🟠 Snapshot is from 29 Oct 2026. Any record created/edited in Salesforce since then is not covered. Re-export and diff before loading.
- ⚪ Outdated READMEs (client folder) and the committed `~$` lock file.
- ⚪ Large binaries (xlsx/zip ~100 MB total) are committed to git without LFS — slow clones.

---

## 7. Review workflow for Tim Daikin (recommended order)

1. Read PETUNJUK + the 2-slide guide.
2. **PERUBAHAN KOTA** (458) — fast, mostly bulk approve.
3. **DATA DUPLIKAT – Kota/Kabupaten** (311).
4. **PERUBAHAN KECAMATAN** → **DATA DUPLIKAT – Kecamatan** → **DATA BELUM JELAS – Kecamatan** → **CALON DATA BARU – Kecamatan**.
5. Same order for **Kelurahan**; VALID KELURAHAN "Penetapan ID utama" (1,059) last.
6. Work top-down: a Kelurahan decision often depends on a Kecamatan that must be created or fixed first.

---

## 8. After the review — load plan (🔶 recommendation, not built yet)

Nothing in the repo produces Salesforce upload files yet. Build them from the **filled** workbook into `cleansing/final_upload/`:

| Step | File | Content |
|---|---|---|
| 0 | `backup_before_load/` | Fresh full export of the 4 objects (rollback). |
| 1 | `01_KotaKabupaten_update.csv` | `Id, Name` (approved renames). |
| 2 | `02_KotaKabupaten_insert.csv` | New Kota/Kab (2 candidates max). |
| 3 | `03_Kecamatan_insert.csv` | New Kecamatan (e.g. Tompobulu Maros/Gowa). Capture new IDs. |
| 4 | `04_Kecamatan_update.csv` | `Id, Name, Kota_Kabupaten__c`. |
| 5 | `05_Kelurahan_update.csv` | `Id, Name, Kecamatan__c, Kota_Kabupaten__c` (needs new IDs from step 3). |
| 6 | `06_Kelurahan_insert.csv` | Only rows confirmed as truly new. |
| 7 | `07_repoint_children.csv` | Children of duplicates → kept ID (Kecamatan, Kelurahan, **and any other objects that reference these records** — accounts, work orders, etc. are NOT analysed in this repo). |
| 8 | `08_deactivate_duplicates.csv` | Only after step 7 succeeds. Prefer deactivate over delete. |

Rules: empty cell = do not change; process Provinsi → Kota → Kecamatan → Kelurahan; validate every file against the snapshot (IDs exist, no ID in two actions, no cycle).

---

## 9. Reproducing the technical output

```bash
pip install -r cleansing/requirements.txt
```
```bash
python -m unittest discover -s cleansing/tests -v
```
```bash
python cleansing/scripts/cleanse.py --output-dir /tmp/regional-trial
```
```bash
python cleansing/scripts/review_dan_terjemahkan.py --input-dir "$PWD" --output-dir /tmp/regional-trial
```

Daikin workbook script history (order they were introduced, from git log): `update_regional_client_workbook` → `reclassify_valid_regions` → (Daikin file created) → `daikin_parent_review` → `daikin_relation_rows` → `finalize_daikin_review` → `daikin_qualified_renames` → `daikin_review_clarity` → `daikin_review_readability` → `merge_daikin_changes` → `daikin_identity_review` / `polish_daikin_workbook` / `apply_daikin_wide_review` / `kelurahan_wide` / `compact_daikin_notes`. 🔶 Exact arguments per run were not recorded; each script takes `--workbook`, `--pipeline` (extracted ZIP output dir), a **new** `--backup` path, and `--report`.

---

## 10. Open questions for the owner

1. Who in Tim Daikin owns the decisions, and what is the deadline?
2. Are other Salesforce objects (Account, Case, Work Order, Service Territory, etc.) linked to these regional records? They must be re-pointed before duplicates are removed.
3. Is the master final, or can it be corrected (odd casing, spacing, the 4 duplicate master paths)?
4. Should the old files (`01_`, `02_`, old ZIPs, management_summary) be archived or removed from the branch?
5. Will a fresh Salesforce export be taken before loading (recommended)?

---

## 11. 🤖 Guide for a new analyst or AI model (read this before answering any question)

This section exists so that **any** person or model (Claude, ChatGPT/Codex, Gemini, …) can answer questions such as *"why does ID X have no recommended ID?"* or *"why is this row in PERUBAHAN?"* without re-reading all the scripts.

### 11.1 Ground rules from the owner (decided in earlier sessions)
1. **Focus only on** `Daikin_Cleansing_Data_Regional.xlsx`. Ignore `01_REVIEW_CLIENT_SEDERHANA.xlsx` and `02_REVIEW_CLIENT_DATA_REGIONAL.xlsx`.
2. All Tim Daikin decision columns are **still empty** (no client input yet).
3. **Do not change any file** (workbook, scripts, data) unless the owner explicitly asks. Answering = read-only.
4. Answer in **Bahasa Indonesia**, professional but simple. Separate **verified facts** (checked in data) from **assumptions/recommendations**. Point out weak assumptions and suggest a better approach.
5. Never send the owner's personal data to external services.
6. All work lives on branch `cleansing/service-territory-review-2026-10-29`. `main` has only raw inputs.

### 11.2 Fastest way to investigate one ID ✅ (tested)
```bash
python cleansing/tools/lookup_id.py a1nJ4000000KfOXIA0
```
Read-only. Prints, in ~30 s: (1) raw Salesforce CSV row, (2) pipeline status, (3) master target inventory for the current **and** candidate locations plus their parents, (4) pipeline candidates, (5) every Daikin workbook row containing the ID (any sheet). Add `--skip-workbook` for a ~5 s answer from CSV/pipeline only. Needs `openpyxl` (see `cleansing/requirements.txt`).

### 11.3 ID prefixes (Salesforce object keys in this org) ✅
| Prefix | Object | Raw file | Parent field(s) |
|---|---|---|---|
| `a3g` | Provinsi__c | `Provinsi.csv` | – |
| `a1o` | Kota_Kabupaten__c | `Kota Kabupaten.csv` | `Provinsi__c` |
| `a1p` | Kecamatan__c | `Kecamatan.csv` | `Kota_Kabupaten__c` |
| `a1n` | Kelurahan__c | `Kelurahan.csv` | `Kecamatan__c` (main), `Kota_Kabupaten__c` (direct city), `Kecamatans__c` (legacy) |

🔶 IDs with `J4` after the prefix appear to be older records and `fC` newer ones (observation, not verified for every record). ✅ Raw CSVs are **cp1252** encoded.

### 11.4 Manual lookup recipe (if the tool cannot be used)
```python
import pandas as pd, zipfile
rid = 'a1nJ4000000KfOXIA0'
raw = pd.read_csv('Kelurahan.csv', dtype=str, encoding='cp1252', keep_default_na=False)
z = zipfile.ZipFile('cleansing/Salesforce_cleansing_CSVs_and_scripts.zip')
rec = pd.read_csv(z.open('cleansing/output/05_All_Records/Kelurahan_all_records.csv'), dtype=str, keep_default_na=False)
inv = pd.read_csv(z.open('cleansing/output/04_Master_Targets/Master_target_inventory.csv'), dtype=str, keep_default_na=False)
cand = pd.read_csv(z.open('cleansing/output/03_Manual_Review/Review_candidates.csv'), dtype=str, keep_default_na=False)
wb = pd.read_excel('cleansing/client_review/Mandatory for Client/Daikin_Cleansing_Data_Regional.xlsx', sheet_name=None, dtype=str)
print(raw[raw.Id == rid].T, rec[rec.Id_Sumber == rid].T, cand[cand.Id_Sumber == rid].T)
print(inv[inv.Hierarki_Master.str.contains('Tompobulu')])           # location of interest
```
Workbook ID column per sheet: `Id Salesforce` (VALID *), `Id Data` (PERUBAHAN *), `Id Duplikat` / `Id Yang Dipertahankan` (DATA DUPLIKAT), `Id Sumber` (DATA BELUM JELAS, PILIHAN MAPPING). CALON DATA BARU has no source ID (it lists master locations).

### 11.5 Status dictionary

**A. Pipeline `Status` (05_All_Records) → meaning → where it usually appears in the Daikin workbook**

| Pipeline status (Indonesian / English code) | Meaning | Usual Daikin sheet |
|---|---|---|
| `VALID_RECORD_UTAMA` / VALID_CANONICAL | Chosen ID, name and parents match master | VALID * |
| `USULAN_UPDATE_RECORD_UTAMA` / CANONICAL_UPDATE_PROPOSED | Chosen ID; name and/or parent ID must change | PERUBAHAN * |
| `DUPLIKAT_DIPETAKAN` / MAPPED_DUPLICATE | Same location as another chosen ID | DATA DUPLIKAT ("Usulan duplikat — pemeriksaan sebelumnya") |
| `COCOK_MASTER_ID_TARGET_BELUM_TERVERIFIKASI` / MAPPED_TARGET_UNRESOLVED | Location matches but no verified main ID for it | VALID KELURAHAN "Penetapan ID utama" (1,059), DATA BELUM JELAS "Lokasi cocok; ID perlu diperiksa", or moved by Daikin scripts to PERUBAHAN / DATA DUPLIKAT |
| `TINJAU_KONFLIK_INDUK` / REVIEW_PARENT_CONFLICT | Kelurahan: kecamatan's city ≠ direct city | DATA BELUM JELAS ("Wilayah yang tercatat berbeda" or "Lokasi dari teks") |
| `TINJAU_INDUK_HASIL_PEMULIHAN` / REVIEW_RECOVERED_PARENT | Parent recovered from text/legacy field | DATA BELUM JELAS ("Lokasi perlu dikonfirmasi") or PERUBAHAN |
| `TINJAU_BELUM_COCOK` / REVIEW_UNMATCHED | Name not found inside its parent, or parent unknown | DATA BELUM JELAS |

⚠️ The Daikin post-processing scripts **move some rows** between sheets (same-ID repairs → PERUBAHAN, name-variation/typo duplicates → DATA DUPLIKAT). Never infer the sheet from the status alone; check with the lookup tool.

**B. `Hasil_Verifikasi_Target` (Master_target_inventory) — is there a main ID for a master location?**

| Code | Meaning |
|---|---|
| `ID_MASTER_TERVERIFIKASI` | ID from master sheet verified against the full hierarchy → main ID |
| `RECORD_UNIK_DENGAN_NAMA_MASTER` | No master ID; exactly one record with the exact master name → main ID |
| `SUMBER_COCOK_UNIK_PERLU_PERUBAHAN_NAMA` | One matching record, needs rename → main ID |
| `TINJAU_KONFLIK_ID_MASTER` | Master gives an ID that does not verify → no main ID |
| `TINJAU_BEBERAPA_CALON_RECORD_UTAMA` | Several exact-name records → no main ID until chosen |
| `BELUM_ADA_RECORD_UTAMA_TERVERIFIKASI` | No usable record → CALON DATA BARU (`USULAN_INSERT_SETELAH_INDUK_TERSEDIA`) |

**C. Candidate `Status_Verifikasi_ID` → Daikin label ("Rekomendasi Status" / "Status Rekomendasi")** (source: `regional_client_display.py`)

| Code | Daikin label |
|---|---|
| ID_TERVERIFIKASI | ID sesuai lokasi |
| ID_ALTERNATIF_TERVERIFIKASI_UNTUK_REVIEW | Perlu konfirmasi ID utama |
| ID_MASTER_AMBIGU (or several IDs) | Perlu pilih satu ID |
| ID_MASTER_TIDAK_ADA_DALAM_EKSPOR | ID tidak ditemukan di file Salesforce |
| ID_MASTER_BERBEDA_HIERARKI | Lokasi ID perlu diperiksa |
| KONFLIK_RELASI_ID_MASTER | Kabupaten/kota berbeda |
| INDUK_ID_MASTER_PERLU_KONFIRMASI | Hubungan wilayah perlu dicek |
| ID_MASTER_PERLU_KONFIRMASI | ID perlu dikonfirmasi |
| RECORD_TERSEDIA_BELUM_TERVERIFIKASI | ID perlu diperiksa |
| BELUM_ADA_ID_TERVERIFIKASI | ID belum dipastikan |
| KOTA_SUMBER_PERLU_KONFIRMASI | Kabupaten/kota perlu dikonfirmasi |

Overrides: a candidate from full `Combined__c` text → **"Lokasi dari teks; perlu konfirmasi"**; source with unknown parent → **"Wilayah sumber perlu dikonfirmasi"**; cross-level hit → "Nama ditemukan di tingkat lain" (never has an ID).

**D. DATA BELUM JELAS "Status Sederhana"**: "Perlu konfirmasi Tim Daikin" (no safe match), "Lokasi cocok; ID perlu diperiksa" (MAPPED_TARGET_UNRESOLVED), "Wilayah yang tercatat berbeda" (parent conflict), "Lokasi perlu dikonfirmasi" (recovered parent), "Lokasi dari teks; perlu konfirmasi" (Combined__c match).

### 11.6 Column map — Daikin workbook ↔ pipeline
| Daikin sheet / column | Comes from |
|---|---|
| DATA BELUM JELAS · Hierarki Parent Yang Teridentifikasi | `Hierarki_Induk_Terurai` (path of the current parent lookup) |
| DATA BELUM JELAS · Hierarki Kota Langsung | `Hierarki_Kota_Langsung_Terurai` |
| DATA BELUM JELAS · Rekomendasi Nama / Lokasi | rank-1 candidate `Nama_Kandidat` / `Hierarki_Kandidat` |
| DATA BELUM JELAS · Rekomendasi ID Salesforce | `Id_Target_Kandidat`, else `ID_Master_Perlu_Verifikasi`. **Empty = no verified record at that location** (check inventory, §11.7) |
| PILIHAN MAPPING | all candidates + cross-level findings for the same `Id Sumber` |
| PERUBAHAN * · Nilai Usulan (Parent) | `Id_Target` of the parent location in Master_target_inventory |
| PERUBAHAN * · Nilai Usulan (Nama) | last element of the master path (exact master spelling) |
| DATA DUPLIKAT · Id Yang Dipertahankan | `Id_Target` of the location |
| CALON DATA BARU | inventory rows with empty `Id_Target`; "Id Parent Yang Diharapkan" = `Id_Target_Induk`; "Jumlah Data Lama Yang Cocok" = `Jumlah_Sumber_Cocok_Deterministik` (**deterministic matches only** — records sitting in DATA BELUM JELAS are not counted, so 0 does not mean "no record exists") |

### 11.7 Decision tree — "Why does this row have no recommended ID?"
1. Run the lookup tool. Look at section 3 for the **recommended location** and its parents.
2. Recommended location has `Id_Target` empty?
   - Its **parent** also has no ID → the parent must be created first (example: Pucak, §11.8 #1).
   - Parent has an ID → no Salesforce record exists at that exact location yet; the source record itself is the natural candidate once its relations are fixed.
3. Several IDs → "Perlu pilih satu ID".
4. Candidate is a cross-level finding ("Nama ditemukan di tingkat lain") → IDs are **never** filled by design.
5. Parent of the source unknown → only exact-name candidates, no guessing of province.

### 11.8 Worked examples (verified in earlier sessions — reuse as answer patterns)
1. **`a1nJ4000000KfOXIA0` Pucak — no recommended ID (DATA BELUM JELAS).** Kecamatan__c = Tompobulu `a1pJ40000008Y5aIAE` (Kab. Bantaeng) but direct city = Kab. Maros `a1oJ40000009JNTIA2` → `TINJAU_KONFLIK_INDUK`. `Combined__c` "Pucak,Tompobulu, Maros, Sulawesi Selatan 90565" matches master path Sulawesi Selatan | Kab. Maros | Tompobulu | Pucak. Master has 3 Tompobulu (Bantaeng, Gowa, Maros); Salesforce has only the Bantaeng one, so Tompobulu-Maros has no ID → Pucak-Maros has no ID. Fix: create Kecamatan Tompobulu (Kab. Maros), then update Pucak's `Kecamatan__c`; **keep** ID `a1nJ4000000KfOXIA0` and do not insert a new Pucak although CALON DATA BARU lists it with 0 matches. Same pattern: Benteng Gajah, Bonto Manurung, Bonto Somba, Toddolimae (Maros) and 7 Gowa kelurahan.
2. **PERUBAHAN KECAMATAN "Nama" rows that look unchanged.** All 66 differ. Compare **Nilai Sekarang vs Nilai Usulan** (not Nama Data). 49 case only (`PUJUT`→`Pujut`), 6 spacing (`Bojonggede`→`Bojong Gede`), 11 comma suffix removed (`Kandis, Ogan Ilir`→`Kandis`). Matching ignores case/spaces; rename proposal compares exact text (`cleanse.py`: `Source_Name != master name`). Some follow odd master casing (`Muko-Muko`→`Muko-muko`). 11 IDs also have a separate Parent row.
3. **"Banjar" `a1oJ40000009JKeIAM` (Jawa Barat).** User column `Name Changes` says `Kab. Banjar`, which is in Kalimantan Selatan. Correct recommendation is Kota Banjar `a1ofC00000EcXD8QAN` (record already exists) → likely duplicate.
4. **Kab. Kupang in CALON DATA BARU.** Both "Kupang" `a1oJ40000009UJTIA2` and "Kupang Nusa Tenggara Timur" `a1oJ40000009UJdIAM` have `Name Changes` = Kota Kupang. 🔶 One may really be Kab. Kupang; check its Kecamatan children.
5. **Madura `a1oJ40000009JPKIA2` (Kota/Kab, Jawa Timur).** Name exists only as kelurahan elsewhere; the automatic "Madiun" guess was deliberately removed (`finalize_daikin_review.py`). Needs owner decision on level/location.

### 11.9 How to answer the owner
- Start with the direct answer (one or two sentences), then the evidence as a small table (raw value → master → workbook), then the reason in the code (file + rule), then a concrete recommendation and which yellow columns to fill.
- Label what is ✅ verified vs 🔶 assumption.
- If a pattern affects more rows than the one asked about, quantify it and offer a full list — do not change files without permission.

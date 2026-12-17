# Migration Handover — Salesforce Regional Data Cleansing (ChatGPTWorkSpace)

| Item | Value |
|---|---|
| Repository | `salvianwork/ChatGPTWorkSpace` |
| Working branch (all cleansing work) | `cleansing/service-territory-review-2026-10-29` (last commit `ae77115`, 2026-11-09) |
| `main` branch | Raw inputs only (4 CSV + master xlsx). No cleansing work. |
| Data snapshot | Salesforce export of **29 Oct 2026** |
| Status of client review | **Not started.** All Tim Daikin decision columns are empty (confirmed by owner). |
| Salesforce changes made so far | **None.** Everything is a proposal only. |
| Document prepared | 17 Dec 2026, read-only review. No repo file was changed. |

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

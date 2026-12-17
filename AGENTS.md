# Instructions for AI agents (any model)

This branch holds the Salesforce regional data cleansing work (Provinsi → Kota/Kabupaten → Kecamatan → Kelurahan).

1. **Read `cleansing/MIGRATION_HANDOVER.md` first**, especially §11 "Guide for a new analyst or AI model".
2. The only client deliverable is `cleansing/client_review/Mandatory for Client/Daikin_Cleansing_Data_Regional.xlsx`.
3. To investigate one Salesforce ID, run (read-only):
   `python cleansing/tools/lookup_id.py <ID>`  (add `--skip-workbook` for a faster CSV-only answer)
4. Do **not** modify the workbook, scripts or data unless the owner explicitly asks. Never re-run the `daikin_*` post-processing scripts on the workbook.
5. Answer the owner in Bahasa Indonesia; separate verified facts from assumptions; never send personal data to external services.
6. Tests: `python -m unittest discover -s cleansing/tests` (dependencies in `cleansing/requirements.txt`).

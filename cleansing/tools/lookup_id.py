"""Read-only lookup: show everything the repo knows about one Salesforce region ID.

Usage (from the repository root):
    python cleansing/tools/lookup_id.py a1nJ4000000KfOXIA0
    python cleansing/tools/lookup_id.py a1nJ4000000KfOXIA0 --skip-workbook   # faster, CSV/pipeline only

Sources printed, in order:
  1. Raw Salesforce CSV row (repo root, cp1252)
  2. Pipeline status row   (ZIP: 05_All_Records/<Level>_all_records.csv)
  3. Master target inventory for current and candidate locations (and their parents)
  4. Pipeline review candidates (ZIP: 03_Manual_Review/Review_candidates.csv)
  5. Every row in Daikin_Cleansing_Data_Regional.xlsx that contains the ID (any sheet, any column)

Nothing is written. Salesforce is never contacted.
"""
import argparse
import csv
import io
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ZIP = ROOT / 'cleansing' / 'Salesforce_cleansing_CSVs_and_scripts.zip'
WORKBOOK = ROOT / 'cleansing' / 'client_review' / 'Mandatory for Client' / 'Daikin_Cleansing_Data_Regional.xlsx'
# Salesforce key prefixes observed in this org's exports.
LEVELS = {
    'a3g': ('Provinsi', 'Provinsi.csv', 'Provinsi'),
    'a1o': ('Kota/Kabupaten', 'Kota Kabupaten.csv', 'KotaKabupaten'),
    'a1p': ('Kecamatan', 'Kecamatan.csv', 'Kecamatan'),
    'a1n': ('Kelurahan', 'Kelurahan.csv', 'Kelurahan'),
}
csv.field_size_limit(sys.maxsize)


def show(title, row):
    print(f'\n=== {title}')
    if not row:
        print('  (not found)')
        return
    for k, v in row.items():
        if v not in (None, ''):
            text = str(v).replace('\n', '\n      ')
            print(f'  {k}: {text}')


def zip_rows(z, member):
    with z.open(member) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding='utf-8-sig', newline=''))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('id')
    p.add_argument('--skip-workbook', action='store_true')
    a = p.parse_args()
    rid = a.id.strip()
    level = LEVELS.get(rid[:3])
    if not level:
        sys.exit(f'Unknown ID prefix {rid[:3]!r}; expected one of {sorted(LEVELS)}')
    label, raw_file, prefix = level
    print(f'ID {rid}  ->  object level: {label}')

    with (ROOT / raw_file).open(encoding='cp1252', newline='') as f:
        show(f'1. Raw Salesforce CSV ({raw_file})', next((r for r in csv.DictReader(f) if r['Id'] == rid), None))

    z = zipfile.ZipFile(ZIP)
    rec = next((r for r in zip_rows(z, f'cleansing/output/05_All_Records/{prefix}_all_records.csv')
                if r['Id_Sumber'] == rid), None)
    show(f'2. Pipeline status ({prefix}_all_records.csv)', rec)

    cands = [r for r in zip_rows(z, 'cleansing/output/03_Manual_Review/Review_candidates.csv') if r['Id_Sumber'] == rid]
    paths = set()
    for c in cands:
        parts = c['Hierarki_Kandidat'].split(' | ')
        paths.update(' | '.join(parts[:i]) for i in range(1, len(parts) + 1))
    if rec:
        target = [rec[k] for k in ['Provinsi_Target', 'KotaKabupaten_Target', 'Kecamatan_Target', 'Kelurahan_Target'] if rec.get(k)]
        if target:
            paths.update(' | '.join(target[:i]) for i in range(1, len(target) + 1))
        for k in ['Hierarki_Induk_Terurai', 'Hierarki_Kota_Langsung_Terurai']:
            if rec.get(k):
                parts = rec[k].split(' | ')
                paths.update(' | '.join(parts[:i]) for i in range(1, len(parts) + 1))
    inv = [r for r in zip_rows(z, 'cleansing/output/04_Master_Targets/Master_target_inventory.csv')
           if r['Hierarki_Master'] in paths or rid in r['Id_Target'] or rid in r['Id_Dalam_Sheet_Master']]
    print('\n=== 3. Master target inventory (current + candidate locations and their parents; empty Id_Target = no verified record yet)')
    for r in sorted(inv, key=lambda r: len(r['Hierarki_Master'])):
        print(f"  {r['Hierarki_Master']}\n      Id_Target={r['Id_Target'] or '-'}  Hasil={r['Hasil_Verifikasi_Target']}  "
              f"Id_Sheet_Master={r['Id_Dalam_Sheet_Master'] or '-'}  Sumber_Cocok={r['Jumlah_Sumber_Cocok_Deterministik']}  "
              f"Tindakan={r['Tindakan_Penyediaan_Target']}")
    if not inv:
        print('  (none)')

    print(f'\n=== 4. Pipeline review candidates ({len(cands)})')
    for r in cands:
        print(f"  #{r['Urutan']} {r['Hierarki_Kandidat']}\n      Id_Target_Kandidat={r.get('Id_Target_Kandidat') or '-'}  "
              f"Status_ID={r.get('Status_Verifikasi_ID', '')}  Jenis={r.get('Jenis_Rekomendasi', '')}\n      Alasan: {r['Alasan'][:300]}")

    if a.skip_workbook:
        return
    print(f'\n=== 5. Daikin workbook rows containing the ID (reading ~18 MB, about 30 seconds)')
    import openpyxl
    t = time.time()
    wb = openpyxl.load_workbook(WORKBOOK, read_only=True, data_only=True)
    for ws in wb.worksheets:
        rows = ws.iter_rows(values_only=True)
        header = next(rows, None)
        for n, row in enumerate(rows, 2):
            if any(isinstance(c, str) and rid in c for c in row):
                hit_cols = [h for h, c in zip(header, row) if isinstance(c, str) and rid in c]
                show(f'{ws.title} row {n} (ID found in: {", ".join(map(str, hit_cols))})', dict(zip(header, row)))
    print(f'\n(workbook scanned in {time.time() - t:.0f}s)')


if __name__ == '__main__':
    main()

# POST-TEST DIAGNOSIS. Cross-checks the Y-9C source CSV (used for the 2025-26 lines) against the raw FFIEC bulk
# archives that exist in the repo for 2024Q3 and 2024Q4 (the latest archives present). Archives are treated as
# untrusted data: read only, stdlib zipfile, never extracted to disk. Run: python3 -I 07_crosscheck_2024_archives.py <repo_root>
import csv, os, re, sys, zipfile
ROOT = sys.argv[1]
ARCH = os.path.join(ROOT, "y9c_source/ffiec_bulk_archives")
MS = "2162966"
CODES = ["A220", "C888", "C886", "4070", "B492", "4483", "B497", "C887", "C386", "C387", "B491", "B493", "8560", "8561", "B496", "4079", "4135", "4107", "4073", "4093"]
src = {r["ReportDate"]: r for r in csv.DictReader(open(os.path.join(ROOT, "y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv")))}
def read_row(fn):
    z = zipfile.ZipFile(os.path.join(ARCH, fn))
    txt = [n for n in z.namelist() if n.lower().endswith(".txt")][0]
    lines = z.read(txt).decode("latin-1").splitlines()
    hdr = lines[0].split("^")
    i_rssd = hdr.index("RSSD9001")
    for ln in lines[1:]:
        parts = ln.split("^")
        if parts[i_rssd] == MS:
            cols = {}
            for c in CODES:
                for pref in ("BHCK", "BHBC"):
                    if pref + c in hdr:
                        cols[c] = float(parts[hdr.index(pref + c)]) / 1e6
                        break
            return cols
    raise SystemExit(f"MS row not found in {fn}")
out = []
for date, fn in (("2024-09-30", "BHCF20240930.ZIP"), ("2024-12-31", "BHCF20241231.ZIP")):
    arch = read_row(fn)
    s = src[date]
    for c in CODES:
        if c not in arch:
            continue
        sv = float(s["BHCK" + c]) / 1e6
        out.append((date, c, arch[c], sv, arch[c] - sv))
with open(os.path.join(ROOT, "research_diagnosis_20261126/derived/crosscheck_2024_archives.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Report_date", "Y9C_item", "Archive_YTD_bn", "Source_CSV_YTD_bn", "Difference_bn"])
    for r in out:
        w.writerow([r[0], r[1], f"{r[2]:.6f}", f"{r[3]:.6f}", f"{r[4]:.6f}"])
print("max abs difference (bn):", max(abs(r[4]) for r in out), "over", len(out), "items")

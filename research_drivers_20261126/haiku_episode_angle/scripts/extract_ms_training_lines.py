# Extracts Morgan Stanley (RSSD 2162966) Y-9C line items from FFIEC BHCF bulk archives.
# Firewall: only archives dated on or before 2024-06-30 are opened; later files are never read.
# Usage: python3 -I extract_ms_training_lines.py <archive_dir> <out_csv>
import csv, os, re, sys, zipfile

MS_RSSD = "2162966"
CUTOFF = "20240630"
CODES = {
    # total interest income / expense / NII / NIR / NIE
    "4107": "tot_int_income", "4073": "tot_int_expense", "4074": "NII",
    "4079": "tot_nonint_income", "4093": "tot_nonint_expense",
    # interest income lines
    "4069": "ii_trading_assets", "4020": "ii_fed_funds_repo", "4115": "ii_depository_bal",
    "B488": "ii_ust_agency", "B489": "ii_mbs", "4060": "ii_other_sec", "4518": "ii_other",
    # interest expense lines
    "6761": "ie_other_dom_dep", "4172": "ie_foreign_dep", "4180": "ie_fed_funds_repo",
    "4185": "ie_other_borrowed", "4397": "ie_sub_debt", "4398": "ie_other",
    # noninterest income lines
    "A220": "nir_trading", "4070": "nir_fiduciary", "C888": "nir_investment_banking",
    "B492": "nir_servicing", "4483": "nir_service_charges", "B497": "nir_other",
    "C886": "nir_brokerage", "C887": "nir_annuity", "C386": "nir_insurance_uw",
    "C387": "nir_insurance_other", "B491": "nir_venture", "B493": "nir_securitization",
    "8560": "nir_gain_loans", "8561": "nir_gain_oreo", "B496": "nir_gain_other_assets",
    # noninterest expense lines
    "4135": "nie_salaries", "4217": "nie_premises", "4092": "nie_other",
    # balance sheet
    "2170": "total_assets", "2948": "total_liabilities", "HK03": "dep_time_le250k",
    "HK04": "dep_time_gt250k", "BHDM6636": "dep_int_bearing_domestic", "BHFN6636": "dep_int_bearing_foreign",
    "3545": "trading_assets_bs", "3548": "trading_liab_bs", "B528": "loans_hfi", "B989": "reverse_repos",
    "B995": "repos_bs", "3190": "other_borrowed_bs", "1773": "afs_secs", "D961": "htm_secs",
}

def main(arch_dir, out_csv):
    rows = []
    names = sorted(f for f in os.listdir(arch_dir) if re.match(r"BHCF(\d{8})\.ZIP$", f, re.I))
    for fn in names:
        date = re.match(r"BHCF(\d{8})\.ZIP$", fn, re.I).group(1)
        if date > CUTOFF:
            continue  # firewall: never open post-2024Q2 archives
        z = zipfile.ZipFile(os.path.join(arch_dir, fn))
        txt = [n for n in z.namelist() if n.lower().endswith(".txt")][0]
        lines = z.read(txt).decode("latin-1").splitlines()
        hdr = lines[0].split("^")
        idx_rssd = hdr.index("RSSD9001")
        row = None
        for ln in lines[1:]:
            parts = ln.split("^")
            if parts[idx_rssd] == MS_RSSD:
                row = parts
                break
        if row is None:
            raise SystemExit(f"MS row not found in {fn}")
        # map suffix -> column index; prefer BHCK, fall back to BHBC (Y-9C bulk header uses both)
        col = {}
        for i, h in enumerate(hdr):
            m = re.match(r"(BHCK|BHDM|BHFN|BHBC|BHCA|BHCW)([A-Z0-9]{4})$", h)
            if m:
                suf = m.group(2)
                if suf not in col or m.group(1) == "BHCK":
                    col[suf] = i
        rec = {"date": f"{date[:4]}-{date[4:6]}-{date[6:]}"}
        for code, name in CODES.items():
            i = hdr.index(code) if code.startswith("BH") and code in hdr else col.get(code)
            if i is None:
                rec[name] = ""
                continue
            v = row[i].strip()
            rec[name] = v
        rows.append(rec)
    fields = ["date"] + list(CODES.values())
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print("rows written:", len(rows), "first:", rows[0]["date"], "last:", rows[-1]["date"])

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

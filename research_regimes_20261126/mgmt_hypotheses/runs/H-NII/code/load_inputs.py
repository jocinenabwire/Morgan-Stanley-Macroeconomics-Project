"""H-NII loader. Training-only firewall: every record is gated on its leading period key
(or on the origin/target keys for the NII control file) BEFORE its payload is parsed.
Records with any key after 2024 Q2 are skipped without being tokenised. Rates are
gated on the quarter key and additionally restricted to 2008 Q1 onward (lag history only)."""
import csv, os, re, hashlib

MH = "/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/research_regimes_20261126/mgmt_hypotheses"
D00 = os.path.join(MH, "data", "ms")
D02 = os.path.join(MH, "data", "drivers")
CUTOFF = (2024, 2)          # last allowed period (inclusive); 2024 Q3+ is never materialised
RATE_LO = (2008, 1)         # rate history used only for lags of 2009 origins

SKIP_LOG = []               # (file, key_field, n_skipped)

def qkey(s):
    m = re.match(r"^\s*\"?(\d{4})\s*Q([1-4])\"?\s*$", s)
    if not m:
        raise ValueError("unparseable quarter key: %r" % s)
    return (int(m.group(1)), int(m.group(2)))

def qlabel(k):
    return "%04d Q%d" % k

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()

def gated_rows(path, key_field, lo=None, hi=CUTOFF, key_field2=None):
    """Header line first. Each record is gated on the leading raw field of its line (key_field
    must be the first column) before csv tokenisation. Optional second key (key_field2) is
    gated the same way on the raw split of the line (files have no quoted commas before it)."""
    kept, skipped = [], 0
    with open(path, newline="", encoding="utf-8") as f:
        header = next(csv.reader([f.readline()]))
        ki = header.index(key_field)
        assert ki == 0, "gate expects the period key to lead the record: %s" % key_field
        for line in f:
            if not line.strip():
                continue
            k = qkey(line.split(",", 1)[0])
            if k > hi or (lo is not None and k < lo):
                skipped += 1
                continue
            rec = next(csv.reader([line]))
            kept.append(dict(zip(header, rec)))
    SKIP_LOG.append((os.path.basename(path), key_field, skipped))
    return header, kept, skipped

def gated_pair_rows(path, origin_idx, target_idx, origin_hi, target_hi):
    """For the NII control file: gate on origin and target fields from the raw split before
    tokenising the payload. Fields before index max(origin_idx,target_idx) contain no quoted commas."""
    kept, skipped = [], 0
    with open(path, newline="", encoding="utf-8") as f:
        header = next(csv.reader([f.readline()]))
        for line in f:
            if not line.strip():
                continue
            parts = line.split(",", max(origin_idx, target_idx) + 1)
            ko, kt = qkey(parts[origin_idx]), qkey(parts[target_idx])
            if ko > origin_hi or kt > target_hi:
                skipped += 1
                continue
            kept.append(dict(zip(header, next(csv.reader([line])))))
    SKIP_LOG.append((os.path.basename(path), "origin/target", skipped))
    return header, kept, skipped

def load_y9c():
    p = os.path.join(D00, "ms_y9c_training.csv")
    _, rows, _ = gated_rows(p, "quarter", hi=CUTOFF)
    out = {}
    for r in rows:
        k = qkey(r["quarter"])
        out[k] = {c: float(r[c]) for c in ["II", "IE", "NIR", "NIE", "NII", "PPNR", "Comp_salaries", "Total_assets_pit"]}
    return out, sha256(p)

def load_balance():
    p = os.path.join(D02, "balance_training.csv")
    _, rows, _ = gated_rows(p, "quarter", hi=CUTOFF)
    out = {}
    for r in rows:
        k = qkey(r["quarter"])
        out[k] = dict(A=float(r["total_assets_USD_bn"]), D=float(r["interest_bearing_deposits_USD_bn"]),
                      L=float(r["loans_held_for_investment_USD_bn"]), A_y9c=float(r["y9c_total_assets_USD_bn"]))
    return out, sha256(p)

def load_rates():
    p = os.path.join(D02, "macro_activity_training.csv")
    _, rows, _ = gated_rows(p, "quarter", lo=RATE_LO, hi=CUTOFF)
    out = {}
    for r in rows:
        k = qkey(r["quarter"])
        out[k] = dict(r=float(r["DGS3MO_mean_pct"]), daily_n_text=r["DGS3MO_available_daily_records"])
    return out, sha256(p)

def load_clock():
    p = os.path.join(D00, "ms_clock.csv")
    _, rows, _ = gated_rows(p, "target_quarter", hi=CUTOFF)
    out = {}
    for r in rows:
        if not r["ms_results_date"]:
            continue
        k = qkey(r["target_quarter"])
        out[k] = dict(ms_results_date=r["ms_results_date"], eve_cutoff_ny=r["eve_cutoff_ny"],
                      deadline=r["y9c_deadline_date"], margin_days=int(r["margin_days_deadline_to_eve"]),
                      strict_eve_verified=r["strict_eve_verified"], clock_status=r["clock_status"])
    return out, sha256(p)

def load_F():
    """Saved F training cells only (origins 2017 Q2-2022 Q1, targets <= 2024 Q2). f_path_2024q2.csv is not read here."""
    p = os.path.join(D00, "f_train.csv")
    _, rows, _ = gated_pair_rows(p, 0, 2, origin_hi=(2022, 1), target_hi=CUTOFF)
    cells = {}
    for r in rows:
        o = qkey(r["origin"]); t = qkey(r["target"]); h = int(r["h"])
        cells[(o, h)] = dict(target=t, II=float(r["II"]), IE=float(r["IE"]), NII=float(r["NII"]), NIR=float(r["NIR"]),
                             NIE=float(r["NIE"]), PPNR_F=float(r["PPNR_F"]))
    return cells, sha256(p)

def load_controls():
    p = os.path.join(D00, "nii_controls_train.csv")
    _, rows, _ = gated_pair_rows(p, 1, 2, origin_hi=(2022, 1), target_hi=CUTOFF)
    out = {}
    for r in rows:
        key = (r["model"], qkey(r["origin"]), int(r["lead"]))
        out[key] = dict(target=qkey(r["target"]), pred=float(r["prediction"]))
    return out, sha256(p)

if __name__ == "__main__":
    y, h1 = load_y9c(); b, h2 = load_balance(); rt, h3 = load_rates(); c, h4 = load_clock()
    F, h5 = load_F(); C, h6 = load_controls()
    print("y9c", len(y), min(y), max(y)); print("bal", len(b), min(b), max(b)); print("rates", len(rt), min(rt), max(rt))
    print("clock", len(c), min(c), max(c)); print("F", len(F)); print("ctrl", len(C), sorted({k[0] for k in C}))
    print("skips", SKIP_LOG)

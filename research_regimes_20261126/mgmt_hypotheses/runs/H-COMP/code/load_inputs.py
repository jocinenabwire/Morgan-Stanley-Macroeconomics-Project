"""H-COMP loader. Only in-period (<= 2024 Q2) rows are materialised.
Every file is gated on its leading period key before the payload is used."""
import csv, os, re, hashlib

D00 = "/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/research_regimes_20261126/mgmt_hypotheses/data/ms"
CUTOFF = (2024, 2)

def qkey(s):
    m = re.match(r"^\s*(\d{4})\s*Q([1-4])\s*$", s)
    if not m:
        raise ValueError("unparseable quarter key: %r" % s)
    return (int(m.group(1)), int(m.group(2)))

def qlabel(k):
    return "%04d Q%d" % k

def qshift(k, n):
    y, q = k
    i = y * 4 + (q - 1) + n
    return (i // 4, i % 4 + 1)

def qindex(k):
    return k[0] * 4 + (k[1] - 1)

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()

def gated_rows(path, key_field):
    """Read header, then gate each record on its leading key before parsing values.
    Returns (header, rows_in_period, n_out_of_period_skipped)."""
    kept, skipped = [], 0
    with open(path, newline="") as f:
        rdr = csv.reader(f)
        header = next(rdr)
        ki = header.index(key_field)
        for rec in rdr:
            if not rec:
                continue
            k = qkey(rec[ki])
            if k > CUTOFF:
                skipped += 1
                continue
            kept.append(dict(zip(header, rec)))
    return header, kept, skipped

def load_y9c():
    p = os.path.join(D00, "ms_y9c_training.csv")
    hdr, rows, skipped = gated_rows(p, "quarter")
    out = {}
    for r in rows:
        k = qkey(r["quarter"])
        out[k] = {c: float(r[c]) for c in ["II", "IE", "NIR", "NIE", "NII", "PPNR", "Comp_salaries"]}
        out[k]["quarter"] = r["quarter"]
    return out, skipped, sha256(p)

def load_clock():
    p = os.path.join(D00, "ms_clock.csv")
    hdr, rows, skipped = gated_rows(p, "target_quarter")
    out = {}
    for r in rows:
        k = qkey(r["target_quarter"])
        out[k] = {
            "deadline": r["y9c_deadline_date"],
            "ms_results_date": r["ms_results_date"],
            "eve_cutoff_ny": r["eve_cutoff_ny"],
            "margin_days": r["margin_days_deadline_to_eve"],
            "clock_status": r["clock_status"],
            "strict_eve_verified": r["strict_eve_verified"],
        }
    return out, skipped, sha256(p)

def load_F():
    p = os.path.join(D00, "f_train.csv")
    hdr, rows, skipped = gated_rows(p, "target")
    cells = {}
    for r in rows:
        o = qkey(r["origin"]); t = qkey(r["target"]); h = int(r["h"])
        cells[(o, h)] = {
            "target": t,
            "II": float(r["II"]), "IE": float(r["IE"]), "NII": float(r["NII"]),
            "NIR": float(r["NIR"]), "NIE": float(r["NIE"]), "PPNR_F": float(r["PPNR_F"]),
        }
    return cells, skipped, sha256(p)

if __name__ == "__main__":
    y, s1, h1 = load_y9c()
    c, s2, h2 = load_clock()
    F, s3, h3 = load_F()
    ks = sorted(y)
    print("y9c rows", len(y), "first", qlabel(ks[0]), "last", qlabel(ks[-1]), "skipped", s1, h1)
    print("clock rows", len(c), "skipped", s2, h2)
    print("F cells", len(F), "skipped", s3, h3)
    print("F origins", sorted({k[0] for k in F})[0], sorted({k[0] for k in F})[-1])

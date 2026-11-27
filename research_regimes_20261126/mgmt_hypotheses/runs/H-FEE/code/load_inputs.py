"""H-FEE loader. Firewall: every raw line is gated on its leading quarter key
(regex on the raw text, before csv parsing of the payload). Only rows with
period <= 2024 Q2 are materialised. Out-of-period lines are counted, never printed."""
import csv, os, re, hashlib, io

MS = "/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/research_regimes_20261126/mgmt_hypotheses/data/ms"
DRV = "/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/research_regimes_20261126/mgmt_hypotheses/data/drivers"
CUTOFF = (2024, 2)
QRE = re.compile(r"(\d{4})\s*Q([1-4])")

def qkey(s):
    m = re.match(r"^\s*(\d{4})\s*Q([1-4])\s*$", s)
    if not m:
        raise ValueError("unparseable quarter key: %r" % s)
    return (int(m.group(1)), int(m.group(2)))

def qlabel(k):
    return "%04d Q%d" % k

def qshift(k, n):
    i = k[0] * 4 + (k[1] - 1) + n
    return (i // 4, i % 4 + 1)

def qindex(k):
    return k[0] * 4 + (k[1] - 1)

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()

def gated_rows(path, key_field_index):
    """Record-aware firewall gate. A record starts at a raw line; its leading key
    (0-based column key_field_index) is tested by regex on the raw text BEFORE any
    csv parsing. Out-of-period records are discarded with their continuation lines
    (quote-balance tracking) and never parsed. Returns (header, kept, n_skipped, n_bad)."""
    kept, skipped, bad = [], 0, 0
    with open(path, newline="", encoding="utf-8") as f:
        header = next(csv.reader([f.readline()]))
        rec_lines, keep, quotes = [], None, 0
        def flush():
            nonlocal rec_lines, keep, quotes
            if keep:
                rec = next(csv.reader(io.StringIO("".join(rec_lines))))
                kept.append(dict(zip(header, rec)))
            rec_lines, keep, quotes = [], None, 0
        for line in f:
            if keep is None and rec_lines == []:
                if not line.strip():
                    continue
                parts = line.split(",", key_field_index + 1)
                raw_key = parts[key_field_index].strip().strip('"') if len(parts) > key_field_index else ""
                m = QRE.search(raw_key)
                if not m:
                    nonlocal_bad = True
                    bad += 1
                    keep = False
                else:
                    k = (int(m.group(1)), int(m.group(2)))
                    if k > CUTOFF:
                        skipped += 1
                        keep = False
                    else:
                        keep = True
            rec_lines.append(line)
            quotes += line.count('"')
            if quotes % 2 == 0:
                flush()
        if rec_lines:
            flush()
    return header, kept, skipped, bad

def load_fee():
    p = os.path.join(DRV, "fee_training.csv")
    hdr, rows, skipped, bad = gated_rows(p, 0)
    out = {}
    for r in rows:
        k = qkey(r["quarter"])
        out[k] = r
    return out, skipped, bad, sha256(p)

def load_market():
    p = os.path.join(DRV, "market_quarter_training.csv")
    hdr, rows, skipped, bad = gated_rows(p, 0)
    out = {}
    for r in rows:
        k = qkey(r["quarter"])
        out[k] = r
    return out, skipped, bad, sha256(p)

def load_sec_wm():
    p = os.path.join(MS, "ms_sec_training.csv")
    hdr, rows, skipped, bad = gated_rows(p, 1)
    out = {}
    for r in rows:
        if r["metric"] != "WM_asset_management_revenue":
            continue
        k = qkey(r["quarter"])
        if k in out:
            raise ValueError("duplicate WM quarter %s" % r["quarter"])
        out[k] = r
    return out, skipped, bad, sha256(p)

def load_clock():
    p = os.path.join(MS, "ms_clock.csv")
    hdr, rows, skipped, bad = gated_rows(p, 0)
    out = {}
    for r in rows:
        out[qkey(r["target_quarter"])] = r
    return out, skipped, bad, sha256(p)

if __name__ == "__main__":
    fee, s1, b1, h1 = load_fee()
    mkt, s2, b2, h2 = load_market()
    wm, s3, b3, h3 = load_sec_wm()
    clk, s4, b4, h4 = load_clock()
    print("fee rows", len(fee), "span", qlabel(min(fee)), qlabel(max(fee)), "skipped_out_of_period", s1, "bad", b1)
    print("market rows", len(mkt), "span", qlabel(min(mkt)), qlabel(max(mkt)), "skipped_out_of_period", s2, "bad", b2)
    print("sec WM rows", len(wm), "span", qlabel(min(wm)), qlabel(max(wm)), "skipped_out_of_period(all metrics)", s3, "bad", b3)
    print("clock rows", len(clk), "span", qlabel(min(clk)), qlabel(max(clk)), "skipped", s4, "bad", b4)
    print("sha fee", h1); print("sha market", h2); print("sha ms_sec", h3); print("sha clock", h4)

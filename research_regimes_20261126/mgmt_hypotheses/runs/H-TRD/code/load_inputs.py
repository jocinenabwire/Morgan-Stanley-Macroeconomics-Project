"""H-TRD loader. Every input is gated on its leading period/date key BEFORE the record
payload is parsed or stored. Records whose key is after 2024 Q2 (date after 2024-06-30)
are counted and discarded; they are never materialised.
Test-period files (f_path_2024q2.csv, s2_reproduce_F.R, ms_quarterly_lines, SEC 2025 files)
are NOT opened by this loader."""
import csv, os, re, hashlib

ROOT = "/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/research_regimes_20261126/mgmt_hypotheses"
D00 = os.path.join(ROOT, "data", "ms")
D02 = os.path.join(ROOT, "data", "drivers")
CUTOFF = (2024, 2)
CUTOFF_DATE = "2024-06-30"


def qkey(s):
    m = re.match(r"^\s*(\d{4})\s*Q([1-4])\s*$", s)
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


def gated_records(path, key_fields, mode="quarter"):
    """Read header; for each raw record test its leading key(s) first.
    Returns (header, kept_dicts, n_rejected_after_cutoff). Rejected records are never split or stored."""
    kept, rejected = [], 0
    with open(path, newline="") as f:
        rdr = csv.reader(f)
        header = next(rdr)
        idx = [header.index(k) for k in key_fields]
        for rec in rdr:
            if not rec:
                continue
            if mode == "quarter":
                if any(qkey(rec[i]) > CUTOFF for i in idx):
                    rejected += 1
                    continue
            else:  # ISO date key
                if any(rec[i] > CUTOFF_DATE for i in idx):
                    rejected += 1
                    continue
            kept.append(dict(zip(header, rec)))
    return header, kept, rejected


def load_y9c():
    p = os.path.join(D00, "ms_y9c_training.csv")
    _, rows, rej = gated_records(p, ["quarter"])
    out = {}
    for r in rows:
        k = qkey(r["quarter"])
        out[k] = dict(II=float(r["II"]), IE=float(r["IE"]), NIR=float(r["NIR"]), NIE=float(r["NIE"]),
                      NII=float(r["NII"]), PPNR=float(r["PPNR"]), A220=float(r["NIR_trading_A220"]))
    return out, rej, sha256(p)


def load_clock():
    p = os.path.join(D00, "ms_clock.csv")
    _, rows, rej = gated_records(p, ["target_quarter"])
    out = {}
    for r in rows:
        k = qkey(r["target_quarter"])
        out[k] = dict(quarter_end=r["target_quarter_end"], ms_results_date=r["ms_results_date"],
                      eve_cutoff_ny=r["eve_cutoff_ny"], margin_days=r["margin_days_deadline_to_eve"],
                      clock_status=r["clock_status"], strict_eve_verified=r["strict_eve_verified"],
                      prior_y9c_public_by_assumed=r["prior_y9c_public_by_assumed"])
    return out, rej, sha256(p)


def load_market():
    p = os.path.join(D02, "market_quarter_training.csv")
    _, rows, rej = gated_records(p, ["quarter"])
    out = {}
    for r in rows:
        k = qkey(r["quarter"])
        shares = float(r["shares_avg_session"]) if r["shares_avg_session"] not in ("", None) else None
        vix = float(r["vix_mean"]) if r["vix_mean"] not in ("", None) else None
        out[k] = dict(shares=shares, vix=vix, obs_days=int(r["cboe_observation_days"]),
                      public_by=r["public_by"], period_status=r["period_status"])
    return out, rej, sha256(p)


def load_no_volume():
    p = os.path.join(D02, "cboe_no_volume_dates.csv")
    _, rows, rej = gated_records(p, ["date"], mode="date")
    out = {}
    for r in rows:
        y, m, _d = (int(x) for x in r["date"].split("-"))
        key = (y, (m - 1) // 3 + 1)
        out.setdefault(key, []).append(r["date"])
    return out, rej, sha256(p)


def load_F():
    """Frozen F training cells only (f_train.csv). Gated on target AND origin <= 2024 Q2.
    compact / other / Share / Inflation_factor / n_NII are not read into the run."""
    p = os.path.join(D00, "f_train.csv")
    _, rows, rej = gated_records(p, ["origin", "target"])
    cells = {}
    for r in rows:
        o = qkey(r["origin"]); t = qkey(r["target"]); h = int(r["h"])
        cells[(o, h)] = dict(target=t, II=float(r["II"]), IE=float(r["IE"]), NII=float(r["NII"]),
                             NIR=float(r["NIR"]), NIE=float(r["NIE"]), PPNR_F=float(r["PPNR_F"]))
    return cells, rej, sha256(p)


if __name__ == "__main__":
    y, r1, h1 = load_y9c()
    c, r2, h2 = load_clock()
    m, r3, h3 = load_market()
    nv, r4, h4 = load_no_volume()
    F, r5, h5 = load_F()
    print("y9c", len(y), "rejected", r1, h1)
    print("clock", len(c), "rejected", r2, h2)
    print("market", len(m), "rejected", r3, h3)
    print("no-volume quarters", len(nv), "rejected", r4, h4)
    print("F cells", len(F), "rejected", r5, h5)

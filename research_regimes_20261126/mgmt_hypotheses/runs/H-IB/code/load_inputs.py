"""H-IB loader. Every mixed-period file is read line by line. The leading period key
(quarter in column 1 or 2, or ISO date) is tested on the RAW LINE before the record is
split, CSV-parsed or stored. Records with key after 2024 Q2 (date after 2024-06-30) are
counted and discarded; they are never materialised. Lines whose key cannot be parsed
raise an error (no silent pass). Test-period files (f_path_2024q2.csv, f_train.csv for
F-based benchmarks outside H-IB scope, s2_reproduce_F.R, ms_clock_lines.csv, SEC 2025 files,
macro_activity ipo/bond/M&A columns are read only for their coverage count) are not parsed here."""
import csv, io, os, re, hashlib

ROOT = "/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/research_regimes_20261126/mgmt_hypotheses"
D00 = os.path.join(ROOT, "data", "ms")
D01 = os.path.join(ROOT, "data", "peers")
D02 = os.path.join(ROOT, "data", "drivers")
CUT = (2024, 2)
CUT_DATE = "2024-06-30"
QRE = re.compile(r"^\s*(\d{4})\s*Q([1-4])\s*$")


def qkey(s):
    m = QRE.match(s)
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


def _records(path):
    """Yield complete CSV record strings (joins physical lines inside quoted fields)."""
    with open(path, newline="", encoding="utf-8") as f:
        buf = ""
        for line in f:
            buf += line
            if buf.count('"') % 2 == 0:
                yield buf
                buf = ""
        if buf:
            yield buf


def gated(path, key_col, mode="quarter"):
    """key_col: 0-based index of the leading key field. The raw record string is split only as far
    as the key field (no payload parsing) before the cutoff test. Returns header, kept rows (parsed
    lists) and rejected count, plus a per-key counter of rejected rows (keys only, no payload)."""
    recs = _records(path)
    header_line = next(recs)
    header = next(csv.reader(io.StringIO(header_line)))
    kept, rejected, rej_keys = [], 0, {}
    for rec in recs:
        if not rec.strip():
            continue
        parts = rec.split(",", key_col + 1)            # only the fields up to and including the key
        raw_key = parts[key_col].strip().strip('"')
        if mode == "quarter":
            k = qkey(raw_key)
            if k > CUT:
                rejected += 1
                rej_keys[qlabel(k)] = rej_keys.get(qlabel(k), 0) + 1
                continue
        else:
            if raw_key > CUT_DATE:
                rejected += 1
                rej_keys[raw_key[:4]] = rej_keys.get(raw_key[:4], 0) + 1
                continue
        kept.append(next(csv.reader(io.StringIO(rec))))
    return header, kept, rejected, rej_keys


def rows_as_dicts(header, rows):
    return [dict(zip(header, r)) for r in rows]


def fnum(x):
    if x is None:
        return None
    x = str(x).strip()
    if x in ("", "NA", "NaN", "nan", "None"):
        return None
    return float(x)

"""Bounded-read helpers for D00.

gated_records(): record-level reader for quarter-keyed CSVs. A physical line that starts a record
is gated on its leading quarter/date key; out-of-range records are skipped WITHOUT being joined,
tokenized or converted. Continuation lines of multi-line quoted fields follow their record.
"""
import csv, re

LO = (2009, 1)
HI = (2024, 2)  # last allowed label quarter (inclusive)

def qkey(s):
    """(year, q) for '2009 Q1', '2009Q1', '2009-03-31'; else None."""
    s = s.strip().strip('"')
    m = re.match(r'^(\d{4})\s*Q([1-4])$', s)
    if m:
        return (int(m.group(1)), int(m.group(2)))
    m = re.match(r'^(\d{4})-(\d{2})-(\d{2})$', s)
    if m:
        return (int(m.group(1)), (int(m.group(2)) - 1) // 3 + 1)
    return None

def in_range(k, lo=LO, hi=HI):
    return k is not None and lo <= k <= hi

def gated_records(path, lo=LO, hi=HI):
    """Yield (record_no, row) for header (record 0) plus in-range records. Sets gated_records.stats."""
    kept = skipped = 0
    rec_no = 0
    with open(path, newline='', encoding='utf-8') as f:
        header_line = f.readline()
        yield 0, next(csv.reader([header_line]))
        buf, keep = None, False
        for line in f:
            k = qkey(line.split(',', 1)[0])
            if k is not None:                      # a new record starts here
                if buf is not None:                # flush previous in-range record
                    kept += 1
                    yield rec_no, next(csv.reader([buf]))
                rec_no += 1
                keep = in_range(k, lo, hi)
                if not keep:
                    skipped += 1
                buf = line if keep else None
            elif keep:                             # continuation of an in-range record
                buf += line
        if buf is not None:
            kept += 1
            yield rec_no, next(csv.reader([buf]))
    gated_records.stats = dict(kept=kept, skipped=skipped)

def csv_rows_with_key(path, key_index, key_fn, keep_fn):
    """Single-line CSV: tokenize each record, keep only where key_fn(row[key_index]) passes keep_fn.
    Used where the period key is not the leading field (documented in the log)."""
    out = []
    with open(path, newline='', encoding='utf-8') as f:
        rd = csv.reader(f)
        header = next(rd)
        for i, row in enumerate(rd, start=2):
            if len(row) <= key_index:
                continue
            k = key_fn(row[key_index])
            if keep_fn(k):
                out.append((i, row))
    return header, out

def stream_rows(path, lo=LO, hi=HI):
    """Single-line-record CSVs only (lines file, calendar). Yields (line_no, row) for header (0) and in-range rows.
    Out-of-range rows are skipped on their leading key before the row is tokenized."""
    skipped = 0
    with open(path, newline='', encoding='utf-8') as f:
        header = f.readline()
        yield 0, next(csv.reader([header]))
        for i, line in enumerate(f, start=2):
            k = qkey(line.split(',', 1)[0])
            if not in_range(k, lo, hi):
                skipped += 1
                continue
            yield i, next(csv.reader([line]))
    stream_rows.last_skipped = skipped

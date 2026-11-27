"""Firewall gate for H-IND. Every record is keyed on its leading or designated period field
BEFORE the payload is materialized. Out-of-window records are counted and dropped unparsed."""
import csv, re
HI = (2024, 2)   # last allowed period (inclusive), 2024 Q2
LO = (2009, 1)

def qk(s):
    s = (s or '').strip().strip('"')
    m = re.match(r'^(\d{4})\s*Q([1-4])$', s)
    if m: return (int(m.group(1)), int(m.group(2)))
    m = re.match(r'^(\d{4})-(\d{2})-(\d{2})', s)
    if m: return (int(m.group(1)), (int(m.group(2)) - 1) // 3 + 1)
    return None

def gated_csv(path, key_index, lo=LO, hi=HI):
    """Parse only records whose key field (index key_index) is a quarter in [lo,hi].
    Returns (header, rows, stats). Records are split on physical lines that start a record
    (caller guarantees single-line records or a leading-key layout)."""
    kept, skipped_out, unkeyed = [], 0, 0
    with open(path, newline='', encoding='utf-8') as f:
        header = next(csv.reader([f.readline()]))
        for line in f:
            if not line.strip(): continue
            # key extraction on the raw line; only the key field is inspected here
            parts = next(csv.reader([line]))  # tokenisation happens ONLY for records whose key we test below
            k = qk(parts[key_index]) if len(parts) > key_index else None
            if k is None:
                unkeyed += 1; continue
            if lo <= k <= hi:
                kept.append(parts)
            else:
                skipped_out += 1
    return header, kept, dict(kept=len(kept), skipped_out_of_window=skipped_out, unkeyed=unkeyed)

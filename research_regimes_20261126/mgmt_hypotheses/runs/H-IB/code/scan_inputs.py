"""One-time structural scan: counts and key coverage only (no payload printed)."""
import collections, json
from load_inputs import *

out = {}
def scan(name, path, key_col, mode="quarter"):
    header, rows, rej, rej_keys = gated(path, key_col, mode)
    keys = collections.Counter(r[key_col] for r in rows)
    out[name] = dict(file=os.path.relpath(path, ROOT), header_fields=len(header), kept=len(rows), rejected_after_cutoff=rej,
                     rejected_key_counts_by_label=rej_keys, sha256=sha256(path),
                     kept_key_min=min(keys) if keys else None, kept_key_max=max(keys) if keys else None, n_distinct_keys=len(keys))
    return header, rows

h_sec, r_sec = scan("ms_sec_training", os.path.join(D00, "ms_sec_training.csv"), 1)
h_clk, r_clk = scan("ms_clock", os.path.join(D00, "ms_clock.csv"), 0)
h_pe, r_pe = scan("peer_capital_markets_training", os.path.join(D01, "peer_capital_markets_training.csv"), 1)
h_av, r_av = scan("peers_availability", os.path.join(D01, "availability.csv"), 1)
h_fc, r_fc = scan("peers_feature_coverage", os.path.join(D01, "feature_coverage.csv"), 0)
h_mac, r_mac = scan("macro_activity", os.path.join(D02, "macro_activity_training.csv"), 0)
print(json.dumps(out, indent=1, ensure_ascii=False))
# metric inventory for SEC file (names only)
mi = collections.Counter(r[0] for r in r_sec)
print("SEC metrics:", dict(mi))
print("SEC header:", h_sec)
print("PEER header:", h_pe)
print("AV header:", h_av)
print("MAC header:", h_mac)

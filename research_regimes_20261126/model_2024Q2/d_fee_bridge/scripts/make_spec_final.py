# Step 0: build SPEC_D_FINAL.md = SPEC_D_DRAFT.md + SOL_REVIEW_D.md findings 1-7 applied verbatim.
# Block texts are extracted programmatically from the review's blockquotes (no retyping).
# Rule: each finding's replacement block is inserted ONCE at the first named location (document order);
# the other named locations for that finding are removed. Line numbers refer to the ORIGINAL draft.
import hashlib, sys
D = "research_regimes_20261126/model_2024Q2/d_fee_bridge/"
draft = open(D + "SPEC_D_DRAFT.md", encoding="utf-8").read().split("\n")
rev = open(D + "SOL_REVIEW_D.md", encoding="utf-8").read().split("\n")

# --- extract blockquote paragraphs from the review (1-indexed line numbers recorded for audit)
bq = [(i + 1, l[2:]) for i, l in enumerate(rev) if l.startswith("> ")]
assert [n for n, _ in bq] == [11, 19, 27, 31, 39, 47, 55, 63], [n for n, _ in bq]
B1, B2, B3a, B3b, B4, B5, B6, B7 = [t for _, t in bq]
assert B1.startswith("D is eligible for a single training-only comparison")
assert B3a.startswith("Require 180 matched F, D and CF cells")
assert B3b.startswith("This approval covers the through-2024-Q2 training comparison")
assert B6.startswith("Use training-only inputs or bounded reads")
assert B7.startswith("Use one flat forecast without seasonal adjustment")

def L(n):  # original draft line n (1-indexed)
    return draft[n - 1]

# assert the anchor content of every edit point against the draft
expect = {
 3: "Status: **DRAFT", 13: "## 1. Information cutoff", 15: "- Origin `o` is a reporting quarter",
 24: "- **Nothing dated after the origin**", 50: "All D inputs are filtered", 60: "The IB part is the SEC IS line",
 63: "- **Residual vs WM asset-management", 68: "**Mapping limits", 79: "- **Seasonal indices**",
 80: "- **Persistence:**", 85: "**Rate-eligible quarter**", 95: "", 96: "**Flat asset path.**",
 98: "**Residual forecast", 104: "", 105: "**C888 forecast:**", 110: "", 111: "Flat in `h`.",
 113: "**Sparse-history fallback.**", 114: "", 126: "Predeclared, using the public",
 137: "- **Fallback caveat.**", 183: "- **Why the origin", 185: "- **Role.**", 193: "**Decision.**",
 199: "Otherwise F stays.", 208: "- Mean across the 20 origins", 210: "**Informational score (once, last).**",
 219: "6. Informational score under", 221: "**Firewall.**", 230: "6. **Five of 20", 231: "7. **Vintages.**",
 238: "- **O1.", 239: "- **O2.", 240: "- **O3.", 241: "- **O4.", 242: "- **O5.", 243: "- **O6.",
}
for n, prefix in expect.items():
    assert L(n).startswith(prefix), (n, L(n)[:60])

# --- edit operations on original line numbers: (start, end, replacement_lines) inclusive
ops = []
def rep(a, b, new): ops.append((a, b, new))

# Finding 1
rep(3, 3, [B1])
rep(60, 60, [])
rep(63, 68, [])
rep(238, 238, [])
rep(242, 242, [])
# Finding 2
rep(15, 24, [B2])
rep(231, 231, [])
rep(241, 241, [])
# Finding 3
rep(185, 185, [B3a])
rep(193, 199, [])
rep(208, 208, [L(208),
  "- Report the paired D-minus-CF PPNR and C888 MAE differences on primary origins and the PPNR tie on fallback origins. These subset results are descriptive.",
  "- Report CF versus F descriptively."])
rep(210, 210, [B3b])
rep(219, 219, [])
# Finding 4
rep(126, 137, [B4])
rep(230, 230, [])
rep(239, 240, [])
# Finding 5 (branch formulas; line 96 'Flat asset path' is NOT a branch formula and is kept for Finding 7)
rep(85, 95, [B5, ""])
rep(98, 104, [])
rep(105, 110, [])
rep(113, 114, [])
# Finding 6
rep(50, 50, [B6])
rep(221, 221, [])
# Finding 7
rep(79, 80, [B7])
rep(243, 243, [])

# sentence-level edits (Finding 7 rationale at line 96, seasonal rationale at line 183)
def sub_line(n, old, new=""):
    s = L(n)
    assert s.count(old) == 1, (n, old)
    return s.replace(old, new)
line96 = sub_line(96, " This is consistent with F, which uses a zero future equity return.")
line183 = sub_line(183, " It is seasonally neutral, like the IB part. A single-quarter value would carry its own quarter-of-year index (±5%) and quarterly noise.")
rep(96, 96, [line96])
rep(183, 183, [line183])

# overlap check
covered = {}
for a, b, _ in ops:
    for k in range(a, b + 1):
        assert k not in covered, ("overlap", k, covered[k], (a, b))
        covered[k] = (a, b)

# apply: build output
out = []
ops_by_start = {a: (a, b, new) for a, b, new in ops}
n = 1
while n <= len(draft):
    if n in ops_by_start:
        a, b, new = ops_by_start[n]
        out.extend(new)
        n = b + 1
    else:
        out.append(draft[n - 1])
        n += 1

STATUS_TOP = "FINAL — draft + SOL_REVIEW_D findings 1–7 applied verbatim; written before any D/CF/F score"
final = [STATUS_TOP, ""] + out

appendix = [
"",
"---",
"",
"## Appendix — SOL_REVIEW_D finding → replaced section (mapping)",
"",
"Rule applied: each finding's replacement block is inserted once, at the first named location in document order. Other named locations for that finding are removed (literal reading of \"replace X, Y and Z with the following\"). Line numbers are those of SPEC_D_DRAFT.md.",
"",
"| Finding (SOL_REVIEW_D) | Named target(s) in draft | Where the verbatim block sits in FINAL | Other edits |",
"|---|---|---|---|",
"| 1 — numerator and residual (O1, O5) | status line 3; interpretation lines 60, 63–68; O1 (l.238); O5 (l.242) | §0 status position (replaces line 3, the draft status) | lines 60, 63–68, 238, 242 removed; §4 line 62 kept |",
"| 2 — SEC cutoff and Y-9C vintage (O4) | §1 (l.15–24); §13 item 7 (l.231); O4 (l.241) | §1 body | §13 item 7 and O4 removed; §1 heading kept |",
"| 3 — CF as decision comparator | §10 Role (l.185); §11 Decision (l.193–199); §11 descriptive list (l.201–208); §11 last paragraph (l.210); §12 step 6 (l.219) | §10 Role position (verbatim decision block); §11 last paragraph (second block) | §11 Decision removed; two verbatim descriptive bullets appended to the §11 list; §12 step 6 removed |",
"| 4 — perimeters and fallback (O2, O3) | §7 perimeter/straddling/fallback (l.126–137); §13 item 6 (l.230); O2 (l.239); O3 (l.240) | §7 body | §13 item 6, O2, O3 removed |",
"| 5 — fallback that survives missing SEC data | §6 eligibility and branch formulas (l.85–95, 98–104, 105–110, 113–114) | §6 body (replaces l.85–95) | residual-forecast and C888-forecast formulas and sparse-history paragraph removed; 'Flat asset path' l.96 kept for Finding 7; identities l.115–122 kept |",
"| 6 — literal training firewall | §3 cutoff sentence (l.50); §12 firewall (l.221) | §3 position (l.50) | §12 firewall paragraph removed |",
"| 7 — flat path, seasonal claims (O6) | seasonality/persistence in §5 (l.79–80); rationale l.96; §10 seasonal sentences (l.183); O6 (l.243) | §5 position (l.79–80) | l.96 rationale sentence removed; two seasonal sentences removed from l.183; O6 removed |",
"",
"Status line at top added as requested: \"FINAL — draft + SOL_REVIEW_D findings 1–7 applied verbatim; written before any D/CF/F score\". Parent reference and hash (draft line 4) kept.",
]
final_text = "\n".join(final + appendix) + "\n"
open(D + "SPEC_D_FINAL.md", "w", encoding="utf-8").write(final_text)
print("written", len(final) + len(appendix), "lines")

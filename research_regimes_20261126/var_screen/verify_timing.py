"""Check cutoff and vintage handling, and the stored score and interval invariants."""

import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parent / ".mplconfig"))

import numpy as np
import pandas as pd

from run_screen import BANK_CALENDAR, RANK_ORIGINS, shortlist, snapshot_cache
from screen_data import HERE, LINES, OUTCOMES, REPO, load_bank, load_drivers


def verify_inputs(out):
    original = out / "stand_in_database"
    base, _ = load_drivers(original)
    bank = load_bank(REPO)
    post = pd.read_csv(original / "post_cutoff_rows.csv")
    post["value"] *= 1e9
    post.loc[post.index[0], "variable_id"] = "unregistered_post_cutoff_only"
    long = pd.read_csv(original / "drivers_long.csv")

    with TemporaryDirectory(dir=HERE) as scratch:
        scratch = Path(scratch)
        (scratch / "drivers_meta.csv").write_bytes((original / "drivers_meta.csv").read_bytes())
        pd.concat([long, post]).to_csv(scratch / "drivers_long.csv", index=False)
        new, masked = load_drivers(scratch)
        assert masked == len(post) and masked > 0
        before, after = snapshot_cache(base), snapshot_cache(new)
        for name in before:
            np.testing.assert_array_equal(before[name], after[name])
        s1, audit1, _ = shortlist(base, before, bank)
        s2, audit2, _ = shortlist(new, after, bank)
        assert s1 == s2
        pd.testing.assert_frame_equal(audit1, audit2)
        print(f"PASS {masked} perturbed post-cutoff driver rows leave every origin snapshot and shortlist unchanged")

        for rel in (LINES, OUTCOMES):
            output = scratch / rel
            output.parent.mkdir(parents=True, exist_ok=True)
            x = pd.read_csv(REPO / rel)
            extra = x.iloc[[-1]].assign(Date="2026-12-31")
            pd.concat([x, extra]).to_csv(output, index=False)
        pd.testing.assert_frame_equal(bank, load_bank(scratch))
        print("PASS appended post-cutoff bank rows leave all training target ratios unchanged")

        pd.DataFrame([{"variable_id": "dated", "category": "credit",
                       "transformation_applied": "growth rate",
                       "real_time_vintage_available": True, "publication_lag_quarters": 1}]).to_csv(
            scratch / "drivers_meta.csv", index=False)
        pd.DataFrame([
            {"date": "2019Q4", "variable_id": "dated", "value": 1, "vintage_date": "2020-01-15"},
            {"date": "2019Q4", "variable_id": "dated", "value": 2, "vintage_date": "2020-08-22"},
            {"date": "2019Q4", "variable_id": "dated", "value": 3, "vintage_date": "2024-07-01"},
            {"date": "2020Q2", "variable_id": "dated", "value": 9, "vintage_date": "2020-08-20"},
        ]).to_csv(scratch / "drivers_long.csv", index=False)
        dated = load_drivers(scratch)[0]["dated"]
        q1 = pd.Period("2020Q1", freq="Q")
        q2 = q1 + 1
        q3 = q2 + 1
        i, j = BANK_CALENDAR.get_indexer([q1, q3])
        assert dated.revision_status == "as_of_driver_records"
        assert dated.snapshot(q1)[i] == 1 and dated.snapshot(q2)[i] == 2
        assert np.isnan(dated.snapshot(q2)[j]) and dated.snapshot(q3)[j] == 9
        assert dated.snapshot(BANK_CALENDAR[-1])[i] == 2
        print("PASS dated revisions obey the origin date, quarter lag and final vintage cutoff")


def verify_outputs(out):
    info = json.loads((out / "run_info.json").read_text())
    for name, expected in (("single", info["single_candidates"]*5*4), ("pairs", info["pairs"]*5*4)):
        rows = pd.read_csv(out / f"results_{name}.csv")
        assert len(rows) == expected
        ranked = rows.loc[rows["rank"].notna()]
        assert not ranked.empty and ranked["lags"].eq(1).all() and ranked["bank_form"].eq("level").all()
        for horizon in (1, 4):
            suffix = f"h{horizon}_common"
            assert ranked[f"origins_{suffix}"].eq(len(RANK_ORIGINS)).all()
            assert ranked[f"first_origin_{suffix}"].eq(str(RANK_ORIGINS[0])).all()
            assert ranked[f"last_origin_{suffix}"].eq(str(RANK_ORIGINS[-1])).all()
            available = rows.loc[rows[f"oos_r2_{suffix}"].notna()]
            for metric, benchmark in (("oos_r2", "repeat_last"), ("oos_r2_vs_bank_only", "bank_only")):
                np.testing.assert_allclose(available[f"{metric}_{suffix}"],
                                           1 - available[f"sse_var_{suffix}"]/available[f"sse_{benchmark}_{suffix}"])
        fitted = rows.loc[rows["fit_status"].eq("ok")]
        assert fitted["fit_last"].le("2024Q2").all()
        assert fitted["bootstrap_successful"].ge(fitted["bootstrap_requested"]*0.8).all()
        assert fitted["bootstrap_successful"].le(fitted["bootstrap_requested"]).all()
        for h in (1, 4, 8):
            field = f"fevd_block_h{h}_level"
            lo, hi = fitted[field+"_lo90"], fitted[field+"_hi90"]
            assert lo.between(0, 1).all() and hi.between(0, 1).all()
            assert lo.le(hi).all() and fitted[field].between(0, 1).all()
            if name == "pairs":
                np.testing.assert_allclose(fitted[field], fitted[field+"_reversed"])
                np.testing.assert_allclose(fitted[field], fitted[f"fevd_member_1_h{h}_level"]
                                           + fitted[f"fevd_member_2_h{h}_level"])
        print(f"PASS {name} result coverage, SSE-based scores, cutoff, bootstrap bands and FEVD reconciliation")


if __name__ == "__main__":
    verify_inputs(HERE / "stand_in")
    for directory in sys.argv[1:] or ["stand_in"]:
        out = HERE / directory
        print(f"Checking {out.name} results")
        verify_outputs(out)

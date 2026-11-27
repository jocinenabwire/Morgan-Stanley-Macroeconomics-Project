"""Independent checks on the H-NII training outputs (training period only).
(1) explicit-loop paired block bootstrap p-value for selected contrasts vs the vectorised run;
(2) PPNR identity in the bridged candidate; (3) PPNR error decomposition into NII and NIR-NIE parts;
(4) maximum target and origin in every output file (must be <= 2024 Q2 / 2024 Q1)."""
import sys, os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import hnii_run as H
OUT = os.path.dirname(HERE)
df = H.build_cells(); df["tn"] = [H.N_of(t) for t in df.target]
NA = {s: H.slot_na(df, s) for s in H.SLOTS}
print("(1) explicit-loop bootstrap, all 10000 draws")
for sname, cn in [("EVE", "C_SR"), ("h1", "C_F"), ("path", "PRL")]:
    spec = H.SLOTS[sname]; L = len(spec["spine"]); b = spec["block"]
    seq = H.boot_seq(L, b, np.random.default_rng(H.SEED))
    frame, _ = H.slot_frame(df, sname, NA[sname], eligible_only=False)
    cc, bc, ac, _ = H.CONTRAST[cn]; pos = {t: i for i, t in enumerate(spec["spine"])}
    D = (frame.w*(frame[cc]-frame[ac]).abs()).sum()/frame.w.sum() - (frame.w*(frame[bc]-frame[ac]).abs()).sum()/frame.w.sum()
    by = {}
    for _, r in frame.iterrows():
        by.setdefault(pos[int(r.tn)], []).append((r.w, abs(r[cc]-r[ac]), abs(r[bc]-r[ac])))
    Ds = []
    for k in range(seq.shape[0]):
        a_ = b_ = den = 0.0
        for i in seq[k]:
            for (w, ec, eb) in by.get(int(i), []):
                a_ += w*ec; b_ += w*eb; den += w
        if den > 0: Ds.append(a_/den - b_/den)
    Ds = np.array(Ds)
    p = (1 + np.sum((Ds - D) <= D))/(1 + len(Ds))
    print("  %s %s D=%.4f p=%.5f valid=%d" % (sname, cn, D, p, len(Ds)))
fc = pd.read_csv(os.path.join(OUT, "forecasts.csv"))
print("(2) PPNR identity max |PPNR_cand - (NII_agg + NIR_agg - NIE_agg)| =", float((fc.PPNR_cand - (fc.NII_agg + fc.NIR_agg - fc.NIE_agg)).abs().max()))
q = fc[fc.grid == "Q_primary"].copy()
q["err_nii_cand"] = q.NII_agg - q.actual_NII
q["err_rest_F"] = (q.NIR_agg - q.NIE_agg) - (q.actual_NIR - q.actual_NIE)
q["err_ppnr_cand"] = q.PPNR_cand - q.actual_PPNR
q["err_ppnr_F"] = q.F_PPNR - q.actual_PPNR
g = q.groupby("h").agg(MAE_PPNR_F=("err_ppnr_F", lambda x: x.abs().mean()), MAE_PPNR_cand=("err_ppnr_cand", lambda x: x.abs().mean()),
                       MAE_NII_agg=("err_nii_cand", lambda x: x.abs().mean()),
                       MAE_NIR_minus_NIE_F=("err_rest_F", lambda x: x.abs().mean()))
print("(3) Q primary by lead (USD bn):"); print(g.round(4).to_string())
print("(4) max target", fc.target.max(), "max origin", fc.origin.max())

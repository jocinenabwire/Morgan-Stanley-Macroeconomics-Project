#!/usr/bin/env python3
"""Reproducible Morgan Stanley FR Y-9C seasonality analysis.

Run from the Morgan-Stanley-Macroeconomics-Project repository root:
  python3 research_regimes_20261126/seasonality/run_seasonality.py
All generated files are confined to this script's directory.
"""
from pathlib import Path
import warnings
import platform
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm
import scipy
from statsmodels.tsa.seasonal import STL
from statsmodels.stats.multitest import multipletests
from scipy.stats import kruskal

ROOT = Path.cwd()
OUT = ROOT / "research_regimes_20261126" / "seasonality"
TRAIN_PATH = ROOT / "data_splits" / "train_y9c_outcomes_2009Q1_2024Q2.csv"
LINES_PATH = ROOT / "research_diagnosis_20261126" / "derived" / "ms_quarterly_lines_2009Q1_2026Q3.csv"
CELLS_PATH = ROOT / "research_regimes_20261126" / "model_2024Q2" / "k_test" / "cells_F_K_2017Q3_2024Q2.csv"

plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "figure.dpi": 150})


def qlabel(dates):
    d = pd.to_datetime(dates)
    return d.dt.year.astype(str) + " Q" + (((d.dt.month - 1) // 3) + 1).astype(str)


def make_series(df):
    x = pd.DataFrame({
        "date": pd.to_datetime(df["Date"]),
        "total_assets": df["Total_assets_pit"].astype(float),
        "PPNR": df["PPNR"].astype(float),
        "NII": df["NII"].astype(float),
        "NIR": df["NIR"].astype(float),
        "NIE": df["NIE"].astype(float),
        "Compensation": df["Comp_salaries"].astype(float),
        "A220_trading": df["NIR_trading_A220"].astype(float),
        "C888_IB_advisory_management": df["NIR_IB_advisory_AM_C888"].astype(float),
        "C886_brokerage": df["NIR_brokerage_C886"].astype(float),
    })
    x["NNI"] = x["NIR"] - x["NIE"]
    x["Compensation_share_of_NIR_plus_NII"] = x["Compensation"] / (x["NIR"] + x["NII"])
    x["quarter"] = ((x["date"].dt.month - 1) // 3 + 1).astype(int)
    x["q_label"] = qlabel(x["date"])
    dollar_series = ["PPNR", "NII", "NIR", "NIE", "NNI", "Compensation", "A220_trading", "C888_IB_advisory_management", "C886_brokerage"]
    all_series = dollar_series + ["Compensation_share_of_NIR_plus_NII"]
    for s in dollar_series:
        x[s + "_asset_pct"] = 100 * x[s] / x["total_assets"]
    return x, all_series, dollar_series


def transform_sample(sample, name, dollar_series):
    sample = sample.copy().reset_index(drop=True)
    vars_ = {}
    for s in name:
        vars_[(s, "level")] = sample[s].astype(float)
        if s in dollar_series:
            vars_[(s, "asset_ratio_pct")]=sample[s + "_asset_pct"].astype(float)
        # Seasonal share is already a native ratio; scaling it by assets has no useful interpretation.
        vars_[(s, "qoq_change")] = sample[s].astype(float).diff()
    return sample, vars_


def design(sample):
    t = np.arange(len(sample), dtype=float)
    q = sample["quarter"].to_numpy()
    X = pd.DataFrame({"const": 1.0, "trend": t})
    for k in (2, 3, 4):
        X[f"Q{k}"] = (q == k).astype(float)
    return X


def centered_effects(params):
    raw = np.array([0.0, params.get("Q2", 0.0), params.get("Q3", 0.0), params.get("Q4", 0.0)])
    # Balanced quarterly samples make the arithmetic mean the annual-average seasonal effect.
    return raw - raw.mean()


def hac_test(y, sample, transform, series, window):
    valid = np.isfinite(y.to_numpy())
    ys = y.to_numpy()[valid]
    smp = sample.loc[valid].reset_index(drop=True)
    n = len(ys)
    if n < 12 or smp["quarter"].nunique() < 4:
        return None
    X = design(smp)
    res = sm.OLS(ys, X).fit(cov_type="HAC", cov_kwds={"maxlags": 4, "use_correction": True})
    R = np.zeros((3, X.shape[1]))
    for i, term in enumerate(("Q2", "Q3", "Q4")):
        R[i, list(X.columns).index(term)] = 1
    wt = res.wald_test(R, use_f=True, scalar=True)
    detrend = sm.OLS(ys, sm.add_constant(np.arange(n))).fit()
    groups = [detrend.resid[smp["quarter"].to_numpy() == q] for q in (1, 2, 3, 4)]
    kw = kruskal(*groups, nan_policy="omit")
    effects = centered_effects(res.params)
    mean_y = float(np.mean(ys))
    units = "USD bn" if transform == "level" and series not in ("Compensation_share_of_NIR_plus_NII",) else ("% of assets" if transform == "asset_ratio_pct" else ("ratio" if series == "Compensation_share_of_NIR_plus_NII" and transform == "level" else ("USD bn/qoq" if transform == "qoq_change" and series not in ("Compensation_share_of_NIR_plus_NII",) else "ratio/qoq")))
    pct = effects / mean_y * 100 if abs(mean_y) > 1e-10 else np.full(4, np.nan)
    return {
        "sample": window, "series": series, "transformation": transform, "n": n,
        "hac_F": float(np.asarray(wt.statistic)), "hac_df_num": 3, "hac_df_denom": n - X.shape[1],
        "hac_p": float(np.asarray(wt.pvalue)), "kw_H": float(kw.statistic), "kw_p": float(kw.pvalue),
        "mean": mean_y, "units": units, "seasonal_amplitude": float(effects.max() - effects.min()),
        "amplitude_pct_of_mean": float((effects.max() - effects.min()) / mean_y * 100) if mean_y > 1e-10 else np.nan,
        "max_quarter": int(np.argmax(effects) + 1), "max_effect": float(effects.max()),
        "max_effect_pct_mean": float(effects.max() / mean_y * 100) if mean_y > 1e-10 else np.nan,
        "Q1_effect": effects[0], "Q2_effect": effects[1], "Q3_effect": effects[2], "Q4_effect": effects[3],
        "Q1_pct_mean": pct[0], "Q2_pct_mean": pct[1], "Q3_pct_mean": pct[2], "Q4_pct_mean": pct[3],
        "hac_lags": 4,
    }


def get_factor_rows(sample, series_map, window):
    rows = []
    for (series, trans), yy in series_map.items():
        valid = np.isfinite(yy.to_numpy())
        y = yy.to_numpy()[valid]
        smp = sample.loc[valid].reset_index(drop=True)
        if len(y) < 12 or smp["quarter"].nunique() < 4:
            continue
        X = design(smp)
        res = sm.OLS(y, X).fit()
        effects = centered_effects(res.params)
        # STL is applied to each unadjusted transformed series, with additive components.
        stl_factors = np.full(4, np.nan)
        stl_range = np.nan
        if len(y) >= 12:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    stl = STL(y, period=4, robust=True).fit()
                factor = pd.DataFrame({"q": smp["quarter"].to_numpy(), "seasonal": stl.seasonal}).groupby("q").mean()["seasonal"]
                stl_factors = factor.reindex([1,2,3,4]).to_numpy()
                stl_factors = stl_factors - np.nanmean(stl_factors)
                stl_range = float(np.nanmax(stl_factors) - np.nanmin(stl_factors))
            except Exception:
                pass
        mean_y = float(np.mean(y))
        for q in range(1,5):
            rows.append({
                "sample": window, "series": series, "transformation": trans, "quarter": f"Q{q}",
                "linear_trend_deterministic_effect": effects[q-1],
                "deterministic_effect_pct_of_mean": effects[q-1] / mean_y * 100 if mean_y > 1e-10 else np.nan,
                "series_mean": mean_y,
                "stl_mean_seasonal_factor": stl_factors[q-1],
                "stl_factor_pct_of_mean": stl_factors[q-1] / mean_y * 100 if mean_y > 1e-10 else np.nan,
                "stl_peak_to_trough": stl_range,
                "units": ("USD bn" if trans == "level" and series != "Compensation_share_of_NIR_plus_NII" else ("% of assets" if trans == "asset_ratio_pct" else ("ratio" if trans == "level" else ("USD bn/qoq" if series != "Compensation_share_of_NIR_plus_NII" else "ratio/qoq"))))
            })
    return rows


def stability_tests(train):
    rows=[]
    pre=train[train["date"].dt.year <= 2016].copy().reset_index(drop=True)
    post=train[train["date"].dt.year >= 2017].copy().reset_index(drop=True)
    pooled=train.copy().reset_index(drop=True)
    for s in ANALYSIS_SERIES:
        for trans in TRANSFORMS[s]:
            def ytrans(df):
                if trans == "level": return df[s].astype(float).to_numpy()
                if trans == "asset_ratio_pct": return df[s+"_asset_pct"].astype(float).to_numpy()
                return df[s].astype(float).diff().to_numpy()
            # Separate tests for whether seasonality is present in each sub-period.
            for label, df in [("2009Q1_2016Q4",pre),("2017Q1_2024Q2",post)]:
                yy=ytrans(df)
                valid=np.isfinite(yy)
                smp=df.loc[valid].reset_index(drop=True)
                if valid.sum() < 12: continue
                X=design(smp)
                res=sm.OLS(yy[valid],X).fit(cov_type="HAC",cov_kwds={"maxlags":4,"use_correction":True})
                R=np.zeros((3,X.shape[1]))
                for i,term in enumerate(("Q2","Q3","Q4")): R[i,list(X.columns).index(term)]=1
                wt=res.wald_test(R,use_f=True,scalar=True)
                eff=centered_effects(res.params)
                rows.append({"series":s,"transformation":trans,"test":"subperiod_seasonality","sample":label,"n":int(valid.sum()),"statistic":float(np.asarray(wt.statistic)),"p_value":float(np.asarray(wt.pvalue)),"amplitude":float(eff.max()-eff.min()),"Q1_effect":eff[0],"Q2_effect":eff[1],"Q3_effect":eff[2],"Q4_effect":eff[3],"units":("USD bn" if trans=="level" and s!="Compensation_share_of_NIR_plus_NII" else ("% of assets" if trans=="asset_ratio_pct" else "qoq change"))})
            # Test quarter contrasts for a change in seasonality between periods.
            yy=ytrans(pooled); valid=np.isfinite(yy); df=pooled.loc[valid].reset_index(drop=True); yy=yy[valid]
            postflag=(df["date"].dt.year>=2017).astype(float).to_numpy()
            q=df["quarter"].to_numpy(); t=np.arange(len(df),dtype=float)
            X=pd.DataFrame({"const":1.0,"trend":t,"post":postflag,"trend_post":t*postflag})
            for k in (2,3,4):
                dummy=(q==k).astype(float)
                X[f"Q{k}"]=dummy
                X[f"post_Q{k}"]=dummy*postflag
            res=sm.OLS(yy,X).fit(cov_type="HAC",cov_kwds={"maxlags":4,"use_correction":True})
            R=np.zeros((3,X.shape[1]))
            for i,term in enumerate(("post_Q2","post_Q3","post_Q4")): R[i,list(X.columns).index(term)]=1
            wt=res.wald_test(R,use_f=True,scalar=True)
            # Coefficients on post x quarter dummies are quarter-to-Q1 differences.
            qdiff=np.array([0.0,res.params["post_Q2"],res.params["post_Q3"],res.params["post_Q4"]])
            qdiff-=qdiff.mean()
            rows.append({"series":s,"transformation":trans,"test":"seasonality_change_2017_vs_2009_16","sample":"interaction_2009Q1_2024Q2","n":int(valid.sum()),"statistic":float(np.asarray(wt.statistic)),"p_value":float(np.asarray(wt.pvalue)),"amplitude":float(qdiff.max()-qdiff.min()),"Q1_effect":qdiff[0],"Q2_effect":qdiff[1],"Q3_effect":qdiff[2],"Q4_effect":qdiff[3],"units":("USD bn" if trans=="level" and s!="Compensation_share_of_NIR_plus_NII" else ("% of assets" if trans=="asset_ratio_pct" else "qoq change"))})
    return pd.DataFrame(rows)


# Read and validate source inputs.
train_src=pd.read_csv(TRAIN_PATH)
lines=pd.read_csv(LINES_PATH)
assert len(train_src)==62 and len(lines)==71
assert pd.to_datetime(train_src.Date).min()==pd.Timestamp("2009-03-31")
assert pd.to_datetime(train_src.Date).max()==pd.Timestamp("2024-06-30")
assert lines.Quarter.iloc[0]=="2009 Q1" and lines.Quarter.iloc[-1]=="2026 Q3"
# Confirm source alignment/reconciliation before any tests.
train_lines=lines.iloc[:len(train_src)].reset_index(drop=True)
recon_cols={"Total interest income":"II","Total interest expense":"IE","Total noninterest income":"NIR","Total noninterest expense":"NIE","Net interest income":"NII","PPNR":"PPNR"}
recon=[]
for source_col, derived_col in recon_cols.items():
    err=np.asarray(train_src[source_col],float)/1e6-np.asarray(train_lines[derived_col],float)
    recon.append((source_col,float(np.max(np.abs(err)))))
    assert np.max(np.abs(err))<1e-9, (source_col,np.max(np.abs(err)))
full, ANALYSIS_SERIES, DOLLAR_SERIES=make_series(lines)
train=full.iloc[:62].copy().reset_index(drop=True)
full=full.copy().reset_index(drop=True)
assert train["q_label"].iloc[-1]=="2024 Q2" and full["q_label"].iloc[-1]=="2026 Q3"

# Transform registry.
TRANSFORMS={s:["level"]+( ["asset_ratio_pct"] if s in DOLLAR_SERIES else [])+["qoq_change"] for s in ANALYSIS_SERIES}

# Run every primary test on training first; later outcomes are only separately labelled.
test_rows=[]; factor_rows=[]
windows={"TRAIN_2009Q1_2024Q2":train,"FULL_CHECK_2009Q1_2026Q3":full}
for wname, smp0 in windows.items():
    smp, series_map=transform_sample(smp0,ANALYSIS_SERIES,DOLLAR_SERIES)
    for (s,tr),yy in series_map.items():
        row=hac_test(yy,smp,tr,s,wname)
        if row: test_rows.append(row)
    factor_rows.extend(get_factor_rows(smp,series_map,wname))

# Training-only stability comparison; later period ends at the training cutoff.
stab=stability_tests(train)
tests_df=pd.DataFrame(test_rows)
for sample_name, idx in tests_df.groupby("sample").groups.items():
    tests_df.loc[idx,"hac_p_BH_within_sample"]=multipletests(tests_df.loc[idx,"hac_p"],method="fdr_bh")[1]
    tests_df.loc[idx,"kw_p_BH_within_sample"]=multipletests(tests_df.loc[idx,"kw_p"],method="fdr_bh")[1]
for test_name, idx in stab.groupby("test").groups.items():
    stab.loc[idx,"p_BH_within_test_family"]=multipletests(stab.loc[idx,"p_value"],method="fdr_bh")[1]

# Forecast evaluation uses only saved F cells (PPNR_F) and the training actuals (PPNR_A).
cells=pd.read_csv(CELLS_PATH)
assert len(cells)==180 and cells.Origin.nunique()==20 and cells.Lead.min()==1 and cells.Lead.max()==9
assert cells.Origin.iloc[0]=="2017 Q2" and cells.Origin.iloc[-1]=="2022 Q1"
assert np.max(np.abs(cells.PPNR_F-(cells.II-cells.IE+cells.NIR-cells.NIE_F)))<1e-8
actual_lookup=dict(zip(train["q_label"],train["PPNR"]))
cells["actual_ppnr_bn"]=cells.Target.map(actual_lookup)
assert cells.actual_ppnr_bn.notna().all()
assert np.max(np.abs(cells.PPNR_A-cells.actual_ppnr_bn))<1e-8
cells["forecast_error_bn"]=cells.PPNR_F-cells.actual_ppnr_bn # positive = overforecast
cells["abs_error_bn"]=cells.forecast_error_bn.abs()
cells["abs_pct_error"]=cells.abs_error_bn/cells.actual_ppnr_bn.abs()*100
cells["target_quarter"]="Q" + cells.Target.str[-1]
err_q=(cells.groupby("target_quarter",sort=True).agg(n=("forecast_error_bn","size"),mean_error_bn=("forecast_error_bn","mean"),median_error_bn=("forecast_error_bn","median"),sd_error_bn=("forecast_error_bn","std"),mae_bn=("abs_error_bn","mean"),rmse_bn=("forecast_error_bn",lambda x:float(np.sqrt(np.mean(np.square(x))))),mean_abs_pct_error=("abs_pct_error","mean"),mean_actual_bn=("actual_ppnr_bn","mean"),mean_forecast_bn=("PPNR_F","mean")).reset_index())
err_q["n_distinct_targets"] = err_q.target_quarter.map(cells.groupby("target_quarter").Target.nunique())
# Descriptive pooled quarter effect test only. Cluster dependence from overlaps is not addressed by this p value.
qgroups=[cells.loc[cells.target_quarter==f"Q{i}","forecast_error_bn"].to_numpy() for i in range(1,5)]
kw_err=kruskal(*qgroups)
err_q["KW_H_all_cells"]=float(kw_err.statistic)
err_q["KW_p_all_cells_unclustered_descriptive"]=float(kw_err.pvalue)
err_q["error_sign_convention"]="forecast minus actual; positive means overforecast"

# Collapse overlapping forecast cells to one mean error per distinct target quarter for a
# small-sample HAC sensitivity. Each target-quarter mean still averages dependent origins.
target_date=(cells.groupby("Target",sort=True).agg(n_forecasts=("forecast_error_bn","size"),
    mean_error_bn=("forecast_error_bn","mean"),mean_abs_error_bn=("abs_error_bn","mean"),
    mean_lead=("Lead","mean")).reset_index())
target_date["target_quarter"]="Q"+target_date.Target.str[-1]
target_date["target_index"]=np.arange(len(target_date),dtype=float)
Xtd=pd.DataFrame({"const":1.0,"trend":target_date.target_index,"mean_lead":target_date.mean_lead})
qtd=pd.get_dummies(target_date.target_quarter)
for q in ["Q2","Q3","Q4"]: Xtd[q]=qtd[q].astype(float).to_numpy()
td_fit=sm.OLS(target_date.mean_error_bn.to_numpy(),Xtd).fit(cov_type="HAC",cov_kwds={"maxlags":4,"use_correction":True})
Rtd=np.zeros((3,Xtd.shape[1]))
for i,q in enumerate(["Q2","Q3","Q4"]): Rtd[i,list(Xtd.columns).index(q)]=1
td_wald=td_fit.wald_test(Rtd,use_f=True,scalar=True)
td_kw=kruskal(*[target_date.loc[target_date.target_quarter==f"Q{i}","mean_error_bn"].to_numpy() for i in range(1,5)])

# Candidate seasonal adjustment: each origin, estimate calendar-quarter effects in the latest 32 observed PPNR quarters,
# controlling a linear trend; add the target quarter's centered effect to frozen F.
adj_rows=[]
for origin, group in cells.groupby("Origin",sort=False):
    origin_idx=int(np.where(train["q_label"].to_numpy()==origin)[0][0])
    history=train.iloc[max(0,origin_idx-31):origin_idx+1].copy().reset_index(drop=True)
    if len(history)<16 or history.quarter.nunique()<4: continue
    yy=history.PPNR.to_numpy()
    Xh=design(history)
    bh=sm.OLS(yy,Xh).fit().params
    eff=centered_effects(bh)
    for _,cell in group.iterrows():
        tq=int(cell.target_quarter[-1])
        adjustment=float(eff[tq-1])
        adj_rows.append({"Origin":origin,"Target":cell.Target,"Lead":int(cell.Lead),"target_quarter":cell.target_quarter,"actual_ppnr_bn":cell.actual_ppnr_bn,"frozen_forecast_ppnr_bn":cell.PPNR_F,"error_f_minus_actual_bn":cell.forecast_error_bn,"seasonal_adjustment_bn":adjustment,"seasonally_adjusted_forecast_bn":cell.PPNR_F+adjustment,"adjusted_error_bn":cell.PPNR_F+adjustment-cell.actual_ppnr_bn})
adj=pd.DataFrame(adj_rows)
assert len(adj)==180
scores=pd.DataFrame([
 {"forecast":"Frozen F","n":len(cells),"MAE_USD_bn":cells.abs_error_bn.mean(),"signed_error_mean_forecast_minus_actual_bn":cells.forecast_error_bn.mean(),"RMSE_USD_bn":np.sqrt(np.mean(cells.forecast_error_bn**2)),"MAPE_pct":cells.abs_pct_error.mean()},
 {"forecast":"F plus origin-only 32-quarter trend-adjusted seasonal PPNR level effect (exploratory)","n":len(adj),"MAE_USD_bn":np.mean(np.abs(adj.adjusted_error_bn)),"signed_error_mean_forecast_minus_actual_bn":adj.adjusted_error_bn.mean(),"RMSE_USD_bn":np.sqrt(np.mean(adj.adjusted_error_bn**2)),"MAPE_pct":np.mean(np.abs(adj.adjusted_error_bn)/np.abs(adj.actual_ppnr_bn)*100)}
])
# Origin paired improvement diagnostics and absolute adjustment size.
origin_scores=adj.groupby("Origin").apply(lambda g:pd.Series({"n":len(g),"F_MAE_bn":np.mean(np.abs(g.error_f_minus_actual_bn)),"adjusted_MAE_bn":np.mean(np.abs(g.adjusted_error_bn)),"MAE_change_bn":np.mean(np.abs(g.adjusted_error_bn))-np.mean(np.abs(g.error_f_minus_actual_bn)),"mean_adjustment_bn":g.seasonal_adjustment_bn.mean()}),include_groups=False).reset_index()
origin_scores["adjustment_improves_MAE"] = origin_scores.MAE_change_bn < 0

# Write analysis tables and audit notes.
tests_df.to_csv(OUT/"seasonality_tests.csv",index=False)
pd.DataFrame(factor_rows).to_csv(OUT/"seasonal_factors.csv",index=False)
err_q.to_csv(OUT/"forecast_error_by_quarter.csv",index=False)
target_date.to_csv(OUT/"forecast_error_by_target_date.csv",index=False)
pd.DataFrame([{"n_distinct_targets":len(target_date),"test":"HAC F test of quarter effects with linear trend and mean lead","hac_lags":4,"statistic":float(np.asarray(td_wald.statistic)),"p_value":float(np.asarray(td_wald.pvalue)),"KW_H_on_target_means":float(td_kw.statistic),"KW_p_on_target_means":float(td_kw.pvalue),"interpretation":"descriptive sensitivity; target-quarter means average overlapping origins"}]).to_csv(OUT/"forecast_error_pattern_test.csv",index=False)
scores.to_csv(OUT/"forecast_adjustment_scores.csv",index=False)
origin_scores.to_csv(OUT/"forecast_adjustment_by_origin.csv",index=False)
adj.to_csv(OUT/"forecast_adjusted_cells.csv",index=False)
pd.DataFrame(recon,columns=["source_component","max_abs_difference_USD_bn_vs_derived_lines"]).to_csv(OUT/"input_reconciliation.csv",index=False)

# Charts, all based first on the frozen training window except the forecast-cell chart.
train_factors=pd.DataFrame(factor_rows)
train_factors=train_factors[(train_factors["sample"]=="TRAIN_2009Q1_2024Q2")&(train_factors.transformation=="level")]
fig,axes=plt.subplots(2,5,figsize=(11,5.2),constrained_layout=True)
for ax,s in zip(axes.flat,ANALYSIS_SERIES):
    g=train_factors[train_factors.series==s].sort_values("quarter")
    if len(g):
        ax.bar(g.quarter,g.linear_trend_deterministic_effect,color="#2878B5")
        ax.axhline(0,color="black",lw=.6)
        ax.set_title(s.replace("_"," "))
        ax.set_xticks(["Q1","Q2","Q3","Q4"])
        ax.set_ylabel("USD bn" if s!="Compensation_share_of_NIR_plus_NII" else "ratio")
fig.suptitle("Linear-trend-adjusted quarterly effects, training sample (2009 Q1–2024 Q2)")
fig.savefig(OUT/"seasonal_effects_levels_training.png",bbox_inches="tight")
plt.close(fig)

asset_factors=train_factors.iloc[0:0]
all_factors=pd.DataFrame(factor_rows)
asset_factors=all_factors[(all_factors["sample"]=="TRAIN_2009Q1_2024Q2")&(all_factors.transformation=="asset_ratio_pct")]
fig,axes=plt.subplots(2,5,figsize=(11,5.2),constrained_layout=True)
for ax,s in zip(axes.flat,DOLLAR_SERIES):
    g=asset_factors[asset_factors.series==s].sort_values("quarter")
    ax.bar(g.quarter,g.linear_trend_deterministic_effect,color="#E1812C")
    ax.axhline(0,color="black",lw=.6)
    ax.set_title(s.replace("_"," "))
    ax.set_xticks(["Q1","Q2","Q3","Q4"])
    ax.set_ylabel("% of assets")
for ax in axes.flat[len(DOLLAR_SERIES):]: ax.axis("off")
fig.suptitle("Linear-trend-adjusted quarterly effects as % of total assets")
fig.savefig(OUT/"seasonal_effects_asset_ratio_training.png",bbox_inches="tight")
plt.close(fig)

fig,ax=plt.subplots(figsize=(7.2,4.2),constrained_layout=True)
qplot=err_q.sort_values("target_quarter")
ax.bar(qplot.target_quarter,qplot.mean_error_bn,yerr=qplot.sd_error_bn/np.sqrt(qplot.n),capsize=4,color="#4C9F70")
ax.axhline(0,color="black",lw=.8)
ax.set_ylabel("Forecast error, USD bn (F − actual)")
ax.set_title("Frozen F PPNR error by target calendar quarter\n20 training origins, 9 leads; bars show mean ± SE")
fig.savefig(OUT/"frozen_ppnr_errors_by_quarter.png",bbox_inches="tight")
plt.close(fig)

# Human-readable quick run log for exact reproduction and tool availability.
with open(OUT/"run_notes.txt","w") as f:
    f.write(f"Model actually run: Python {platform.python_version()}, pandas {pd.__version__}, statsmodels {sm.__version__}, SciPy {scipy.__version__}, NumPy {np.__version__}, matplotlib {plt.matplotlib.__version__}.\n")
    f.write(f"Training observations: {len(train)}; full sample check: {len(full)}.\n")
    f.write("HAC Bartlett/Newey-West covariance, maxlags=4, small-sample correction; joint test of Q2-Q4 contrasts.\n")
    f.write("Kruskal-Wallis applied to linear-detrended residuals by calendar quarter.\n")
    f.write("STL additive, period=4, robust=True; mean seasonal component by quarter reported.\n")
    f.write("HEGY/Canova-Hansen not run: R package uroot absent; no X-13 executable found.\n")
    f.write("Training source reconciliation maximum absolute error (USD bn):\n")
    for nm,val in recon: f.write(f"  {nm}: {val:.12g}\n")
print("Wrote seasonality outputs under",OUT)
print("Series/tests",len(ANALYSIS_SERIES),"training",len(train),"full",len(full),"forecast cells",len(cells))
print("Forecast scores:\n",scores.to_string(index=False))
print("Quarter errors:\n",err_q.to_string(index=False))
print("Stability tests rows",len(stab))
stab.to_csv(OUT/"seasonality_stability_tests.csv",index=False)

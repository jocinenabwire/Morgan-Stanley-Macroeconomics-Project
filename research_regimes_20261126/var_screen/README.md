# Morgan Stanley VAR driver screen

Run from the root of the `Forecasts` checkout. The command works from any working directory if the script path is absolute. Requires Python 3.9+ with NumPy, pandas 2.0+, SciPy and Matplotlib. The verification script also uses base R.

## Full database

```sh
python3 research_regimes_20261126/var_screen/run_screen.py
```

The default input is `research_regimes_20261126/driver_database/`. The run writes to `research_regimes_20261126/var_screen/full/`. For a database stored elsewhere pass `--driver-dir /path/to/database`. Pass `--out` to select a different output directory inside `var_screen`. The default is 199 bootstrap draws per full training fit. Keep this default for comparisons with the stored stand-in results.

## Reproduce the stand-in

```sh
python3 research_regimes_20261126/var_screen/run_screen.py --stand-in
Rscript research_regimes_20261126/var_screen/verify_screen.R research_regimes_20261126/var_screen/stand_in
python3 research_regimes_20261126/var_screen/verify_timing.py
```

The stand-in uses archived local macro, market, FR Y-9C and SEC-extract inputs. The script regenerates its three database files and provenance manifest inside `stand_in/stand_in_database/`. Results are written to `stand_in/`. The stand-in includes two separate GDP variables. `gdp_real_level` is differenced in logs by the model and `gdp_growth_yoy` is the supplied four-quarter log growth.

To verify the full results against base R, pass the driver database explicitly.

```sh
Rscript research_regimes_20261126/var_screen/verify_screen.R research_regimes_20261126/var_screen/full research_regimes_20261126/driver_database
python3 research_regimes_20261126/var_screen/verify_timing.py stand_in full
```

## Input format and vintages

`drivers_long.csv` has `date`, `variable_id` and `value`. Dates can be ISO dates or quarter labels and map to calendar quarters. Use one row per series and quarter for a fixed snapshot. Optional `vintage_date` supports multiple dated values for each quarter. Supply it on all usable rows for a dated driver. Revisions are selected as of each origin. `post_cutoff_rows.csv` is recorded in provenance when present. The model does not load it for scoring.

`drivers_meta.csv` has `variable_id`, `category`, `transformation_applied`, `real_time_vintage_available` and `publication_lag_quarters`. The lag is the reporting delay in quarters and fractional values are rounded up. Use zero for data assumed available with the origin-quarter state. `transformation_applied` describes the **stored value**. For ambiguous names, supply `screen_transform` with one of `as_is`, `diff` or `log_diff_pct` to select a model transformation. No values are transformed twice when metadata describes the stored change, return, growth rate, gap or spread accurately. Ineligible drivers and scaled copies of the same transformation are recorded in `driver_audit.csv`. See the full-database integration note in `SCREEN_DESIGN.md` for the documented treatment of upstream equity labels and the two-sided GDP trend. Optional `anchor_role` accepts `term_spread`, `output_gap`, `gdp_growth` or `ms_total_assets`. Optional `revision_risk` can identify a documented low-risk snapshot using `rarely_revised`. The audited label distinguishes dated driver inputs from undated historical snapshots. Bank targets and denominators still use the historical snapshot. Precomputed trends and standardized series must be constructed with data available at the observation or vintage date. A row mask cannot reverse leakage in an upstream transformation.

## Results

- [SCREEN_DESIGN.md](SCREEN_DESIGN.md) specifies the cutoff, regressions, shortlist, all measures and testing family.
- `results_single.csv` and `results_pairs.csv` have one row per target × driver specification × lag length × bank form. R² and FEVD use fractions, impulse responses use basis points, and Granger p-values use the usual 0–1 scale. A blank rank indicates incomplete coverage or an unidentified main fit. The `_common` skill fields require all 26 comparisons at their horizon. The `_available` fields give context when the common sample is incomplete. Fields prefixed `early_` and `late_` describe separately refitted subsamples.
- `ranking.md` shows the leading single drivers and pairs, BH and BY results, and the leading singles' sensitivities. The companion PNG charts show forecast skill and four-quarter FEVD with uncertainty.
- `driver_audit.csv`, `pair_shortlist.csv`, `input_manifest.csv` and `run_info.json` record eligibility, selection, input hashes, runtime and software versions. The bank-target ratios are saved for independent checks.

# Real-time forecast log for Morgan Stanley PPNR

A small, tamper-evident log. Every forecast is **frozen and hashed before its outcome is public**, and scored afterwards from the FR Y-9C. It replaces the spent 2024 Q3 – 2026 Q3 test (`final_test_protocol/`) as the project's source of clean evidence: the quarters in that test have been seen, so nothing may be tuned or re-judged on them. Only forecasts frozen in this log count as clean.

Units: USD bn. Identities: NII = II − IE; PPNR = II − IE + NIR − NIE (II total interest income, IE total interest expense, NIR total noninterest income, NIE total noninterest expense; FR Y-9C BHCK4107, 4073, 4079, 4093). Python 3, standard library only.

## 1. The timing rule (what makes a forecast clean)

A quarter's PPNR is effectively public when **Morgan Stanley publishes its quarterly earnings**, mid-month after quarter end. That is weeks before the Y-9C filing. So:

> A forecast is clean only if it is frozen **before the earnings release of its first target quarter**.

`deadlines.csv` holds that deadline for 2026 Q4 … 2028 Q4. Each deadline is **00:00 UTC on the release date** (the whole release day is excluded; releases come out about 07:30 ET).

| First target | Earnings release | Deadline (UTC) | Basis |
|---|---|---|---|
| 2026 Q4 | Thu 2027-01-14 | **2027-01-14T00:00:00Z** | announced by Morgan Stanley |
| 2027 Q1 … 2028 Q4 | not yet announced | 10th of Apr/Jul/Oct/Jan, 00:00 UTC | conservative default |

Morgan Stanley's 2026 releases were 15 Apr, 15 Jul and 14 Oct (8-K exhibits), so the 10th is a few days earlier than reality and errs on the safe side. When Morgan Stanley announces a date: if it is **earlier** than the default, replace the row (tightening is allowed); if later, keep the default. A deadline is never loosened. The scorer applies the stricter of the registry's and the current `deadlines.csv`'s deadline.

`deadlines.csv` also lists the Y-9C due date (40 days after quarter end, 45 after December; nominal, per the FR Y-9C instructions) and an approximate public date (+7 days; an estimate). A target quarter becomes scorable when it appears in `Morgan_Stanley_PPNR_Quarterly_2009_2026.csv` (refresh with `update_y9c_recent.R`, see `Y9C_Update_Guide.md`).

**Freezing windows.** The first target must be the quarter right after the origin, and the origin quarter must already be in the Y-9C file (the benchmarks need it). So a forecast for first target T is possible only after the Y-9C of T−1 is public and before T's earnings deadline. Today (origin 2026 Q3, first target 2026 Q4) the window closes 2027-01-14. For first target 2027 Q1 it opens around late February 2027 (Y-9C for 2026 Q4) and closes 2027-04-10 under the default.

## 2. What may be frozen

One CSV per forecast, one model per file, columns `Model, Date, II, IE, NIR, NIE` in USD bn, ascending **consecutive quarter-ends** starting the quarter after the origin (any number of quarters; the existing format is nine). `Date` is `YYYY-MM-DD`. Optional `NII` and `PPNR` columns are allowed but must equal II − IE and II − IE + NIR − NIE to 1e-8. Values in USD thousands are refused (|value| > 1000 bn).

The file is the forecast; nothing outside the file is scored. Put the model's version and what data it saw in `--model-version` and `--data-cutoff-note`, and, if you can, pass the model code with `--code-file` (its SHA-256 goes in the registry).

## 3. Freezing (the command)

```
python3 realtime_forecast_log/freeze_forecast.py \
    --forecast-file path/to/forecast.csv --origin 2026Q3 --model-version 1.0 \
    --data-cutoff-note "Y-9C through 2026Q3; macro vintage 2026-11-20" \
    --code-file path/to/model_code.R
```

It **refuses and writes nothing** if: the file is malformed or breaks the identities; the clock is at or past the first target's deadline; the Y-9C file already contains any target quarter, or lacks the origin; the first target is not origin + 1; or the forecast id or a frozen file already exists. `--dry-run` runs every check without writing. On success it:

1. copies the file byte for byte to `frozen/<forecast_id>.csv`;
2. writes `frozen/<forecast_id>.benchmarks.csv` (below) from the origin-quarter actuals;
3. appends one line to `registry.csv` with both SHA-256 hashes, freeze time, deadline, the latest Y-9C quarter and file hash at freeze, and (optional) the code hash.

`--now` injects a fake clock for tests. It is refused on the real log, and entries made with it are marked `now_override=1` and rejected by the scorer unless `--allow-injected-clock` is given.

### Benchmarks frozen with every entry

Both come only from actuals known at the origin:

* **Repeat-last**: the origin quarter's II, IE, NIR, NIE carried forward unchanged (PPNR path is therefore the origin PPNR, constant).
* **Seasonal repeat**: the same calendar quarter of the latest year in which it is known: target quarters 1–4 use t − 4 quarters, 5–8 use t − 8, 9–12 use t − 12.

## 4. The git step (you do this after every freeze)

The freeze time comes from your machine's clock; the git history is the independent witness. Right after freezing:

```
cd Morgan-Stanley-Macroeconomics-Project
git add realtime_forecast_log/frozen/<forecast_id>.csv \
        realtime_forecast_log/frozen/<forecast_id>.benchmarks.csv \
        realtime_forecast_log/registry.csv
git commit -m "Freeze forecast <forecast_id>"
git push        # strongly advised: the remote's receive time is a second witness
python3 realtime_forecast_log/freeze_forecast.py --record-commit <forecast_id>
git add realtime_forecast_log/registry.csv && git commit -m "Record freeze commit for <forecast_id>"
```

`--record-commit` fills only the blank `git_commit_at_freeze` cell of that row with the first commit that added the frozen file (it refuses if the file is uncommitted or the cell is filled). The scorer also reads git directly and warns if the file was committed only after its deadline.

## 5. Never edit, never delete

Entries are append-only. A frozen file, its benchmark file and its registry line are never edited, replaced or deleted, including after a mistake or after seeing results. A correction is a **new entry** (new id, `--supersedes <old id>`) frozen before the deadline; the old entry stays and is scored. All entries are scored and reported; none may be dropped afterwards, because choosing the good ones after the fact is exactly what the log prevents. The only permitted change to an existing registry row is filling the blank `git_commit_at_freeze` cell via `--record-commit`. Any other change is detectable by hash, by git history, or by the scorer's checks.

## 6. Scoring

```
python3 realtime_forecast_log/score_log.py
```

Read-only on frozen files; writes `scoreboard.csv` and `scoreboard.md` (use `--outdir` to put them elsewhere). Exit status 1 if any entry fails integrity.

**Integrity checks per entry** (a failure means the entry is listed and *not* scored): frozen file present and SHA-256 equal to the registry; benchmark file hash equal to the one recorded at freeze; the file still validates and matches the registry (model, origin, first target, horizon); freeze time before the deadline; Y-9C at freeze did not already contain the first target; unique ids; not a test-clock entry. Warnings (not failures): git evidence missing or after deadline, registry commit differs from git, origin quarter revised in the Y-9C since freeze (scoring then uses the frozen benchmarks).

**Per quarter.** For every target quarter with a Y-9C outcome, for PPNR, NII, NIR, NIE, II, IE: actual, model, repeat-last, seasonal repeat, error (forecast − actual), absolute % error. NII and PPNR are derived from the components with the identities.

**Cumulative to date.** As quarters arrive the same scoreboard grows: per entry and series, n scored quarters, MAE, MAPE, bias, cumulative actual/forecast/error for the model and both benchmarks, and the number of quarters the model's absolute error beat repeat-last and seasonal-repeat. Pooled rows per model name summarise all scored entry-quarters; entries with overlapping targets are not independent, so treat the pooled numbers as a summary, not a significance test.

Scoring uses FR Y-9C values from `Morgan_Stanley_PPNR_Quarterly_2009_2026.csv`; if the Fed revises a quarter later, re-run after refreshing the file and the revision shows up. There is no pass/fail rule here: judge a model by its running comparison with both benchmarks, over as many independent quarters as accumulate. Decide the standard you will hold a model to *before* the quarters arrive.

## 7. Files

| File | Role |
|---|---|
| `registry.csv` | one line per frozen forecast; starts empty (header only) |
| `frozen/` | frozen forecasts and their benchmark files (append-only) |
| `deadlines.csv` | earnings-release deadlines and Y-9C availability, 2026 Q4 – 2028 Q4 |
| `freeze_forecast.py`, `score_log.py`, `rtlog_common.py` | the tools (common helpers shared) |
| `test_realtime_log.py` | tests; `python3 realtime_forecast_log/test_realtime_log.py -v`, temporary directories only |
| `scoreboard.csv`, `scoreboard.md` | generated by the scorer |

## 8. Limitations

* **The clock is trusted.** Freeze time is the local clock. Git commits (and a push) corroborate it but do not prove it; a determined cheater could back-date. This log is evidence for honest self-discipline, not a notarisation.
* **Information leaks before the release.** Preannouncements, guidance, mid-quarter investor-conference remarks or peers' results can reveal part of a quarter. The deadline is the latest point at which the outcome can be treated as unseen, not proof that nothing was known.
* **Earnings basis versus Y-9C basis.** Scoring uses Y-9C components; the release gives consolidated GAAP figures that are close but not identical, which is why the release date, not the Y-9C filing, is the cut-off.
* **Defaults.** Deadlines after 2026 Q4 are conservative guesses until announced; the Y-9C public dates are estimates.
* **Few, overlapping observations.** Each calendar quarter yields one new outcome; overlapping horizons are serially dependent. Meaningful evidence takes years.
* **Fixed windows.** First target is always origin + 1, so a forecast for 2027 Q1 cannot be frozen until the 2026 Q4 Y-9C is public (about 6 weeks after the release), and entries are only possible in the window described in section 1.
* **Hand edits.** The scripts cannot stop someone editing files by hand; they make it detectable.

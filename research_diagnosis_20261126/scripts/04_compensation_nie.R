# POST-TEST DIAGNOSIS. Q5: was the NIE under-forecast mainly compensation following revenue?
# Uses the frozen NIE components saved by 02_rerun_frozen_equations.R (chk: compact AR path, bridge cost path,
# compensation share, inflation factor) and realized Y-9C salaries (BHCK4135, quarterly from YTD).
OUTD <- "research_diagnosis_20261126"
ms <- read.csv(file.path(OUTD, "derived/ms_quarterly_lines_2009Q1_2026Q3.csv"), stringsAsFactors = FALSE)
S <- readRDS(file.path(OUTD, "derived/rerun_all_subsets.rds"))
chk <- S$chk; act <- S$act
tq <- ms$Quarter[match(as.character(act$Date), as.character(as.Date(ms$Date)))]
tq <- sapply(as.character(act$Date), function(dt) ms$Quarter[ms$Date == dt])
m <- ms[match(tq, ms$Quarter), ]
comp_r <- m$Comp_salaries; nir_r <- m$NIR; nii_r <- m$NII; nie_r <- m$NIE
stopifnot(max(abs(nir_r - act$NIR)) < 1e-6, max(abs(nie_r - act$NIE)) < 1e-6)
frozen_nii <- (act$II * 0) # placeholder replaced below
fr <- read.csv("research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv")
fr <- subset(fr, Model == "GDP, credit and labor vintages")
n_path <- fr$II - fr$IE                     # frozen net-interest path (held fixed in the re-run)
share <- chk$share; infl <- chk$infl; compact <- chk$compact; cost_f <- chk$cost
nir_f <- chk$NIR; nie_f <- chk$NIE
# training-window ratios (2016Q3-2024Q2, 32 quarters) and realized ratios
tr <- ms[ms$Quarter >= "2016 Q3" & ms$Quarter <= "2024 Q2", ]
ratio_tbl <- data.frame(
  Measure = c("Compensation / NIR", "NIE / NIR", "Compensation / (NIR + NII)  [model's share rule]", "NIE / (NIR + NII)"),
  Training_window_mean_2016Q3_2024Q2 = c(mean(tr$Comp_salaries / tr$NIR), mean(tr$NIE / tr$NIR),
                                         mean(tr$Comp_salaries / (tr$NIR + tr$NII)), mean(tr$NIE / (tr$NIR + tr$NII))),
  Realized_2024Q3_2026Q3 = c(sum(comp_r) / sum(nir_r), sum(nie_r) / sum(nir_r),
                             sum(comp_r) / sum(nir_r + nii_r), sum(nie_r) / sum(nir_r + nii_r)),
  Model_share_or_implied_2024Q3_2026Q3 = c(NA, NA, mean(share), NA))
print(ratio_tbl, digits = 4, row.names = FALSE)

# other (non-compensation) NIE, origin rule used by the frozen bridge
known_other <- ms[ms$Quarter <= "2024 Q2", ]
other_hist <- known_other$NIE - known_other$Comp_salaries
other_mean4 <- mean(tail(other_hist, 4))
other_fc <- other_mean4 * infl
other_r <- nie_r - comp_r
comp_bridge_r <- share * (nir_r + nii_r)          # bridge comp with realized revenue (frozen share rule)
comp_bridge_f <- share * (nir_f + n_path)         # bridge comp with the frozen revenue forecast
cum <- function(x) sum(x)
decomp <- data.frame(
  Quarter = tq, Actual_NIE = nie_r, Frozen_NIE = nie_f, Frozen_error = nie_f - nie_r,
  AR_compact_only_error = compact - nie_r,
  Bridge_only_frozen_revenue_error = cost_f - nie_r,
  Bridge_only_realized_revenue_error = (share * (nir_r + nii_r) + other_fc) - nie_r,
  Comp_actual = comp_r, Comp_bridge_frozen_revenue = comp_bridge_f, Comp_bridge_realized_revenue = comp_bridge_r,
  Comp_error_frozen_revenue = comp_bridge_f - comp_r, Comp_error_realized_revenue = comp_bridge_r - comp_r,
  Other_actual = other_r, Other_model = other_fc, Other_error = other_fc - other_r,
  Comp_share_realized = comp_r / (nir_r + nii_r), Comp_share_model = share,
  Revenue_error_NIR_plus_NII = (nir_f + n_path) - (nir_r + nii_r)
)
write.csv(decomp, file.path(OUTD, "derived/compensation_nie_decomposition.csv"), row.names = FALSE)
tot <- data.frame(Series = c("Frozen NIE error", "AR compact only (75% weight) error", "Bridge only, frozen revenue error",
                             "Bridge only, realized revenue error", "Compensation error, frozen revenue",
                             "Compensation error, realized revenue", "Other (non-comp) NIE error"),
                  Cumulative_bn = c(cum(decomp$Frozen_error), cum(decomp$AR_compact_only_error),
                                    cum(decomp$Bridge_only_frozen_revenue_error), cum(decomp$Bridge_only_realized_revenue_error),
                                    cum(decomp$Comp_error_frozen_revenue), cum(decomp$Comp_error_realized_revenue),
                                    cum(decomp$Other_error)))
write.csv(tot, file.path(OUTD, "derived/compensation_nie_totals.csv"), row.names = FALSE)
print(tot, digits = 4, row.names = FALSE)
print(decomp[, c("Quarter", "Actual_NIE", "Frozen_NIE", "Comp_actual", "Comp_bridge_realized_revenue", "Other_actual", "Other_model", "Comp_share_realized", "Comp_share_model")], digits = 4, row.names = FALSE)

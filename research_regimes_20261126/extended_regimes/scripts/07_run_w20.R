# 07_run_w20.R -- DIAGNOSTIC REPLAY WITH A 20-QUARTER WINDOW, all 32 origins (12 new + 20 original).
# Pre-registered in PREREGISTRATION.md. Not the frozen specification (W = 32).
# Writes origin_error_decomposition_extended.csv (long) and origin_findings_extended.csv (wide), both with
# origin-observable and realized regime labels and an origin-set label.
#
# Run from the repository root:
#   Rscript --vanilla research_regimes_20261126/extended_regimes/scripts/07_run_w20.R

source("research_regimes_20261126/extended_regimes/scripts/05_ext_engine.R")
WIN <- 20L
ORIG_NEW <- 22:33      # 2014 Q2 - 2017 Q1
ORIG_OLD <- 34:53      # 2017 Q2 - 2022 Q1 (the frozen 20 origins)
ORIGINS <- c(ORIG_NEW, ORIG_OLD)
stopifnot(q[min(ORIGINS)] == "2014 Q2", q[max(ORIGINS)] == "2022 Q1")

long <- list(); wide <- list(); regs <- list()
for (o in ORIGINS) {
  t0 <- proc.time()[["elapsed"]]
  d <- decompose_origin_w(o, WIN)
  set_label <- if (o %in% ORIG_OLD) "original20" else "new12"
  wide[[length(wide) + 1L]] <- cbind(origin_set = set_label, d$wide)
  long[[length(long) + 1L]] <- cbind(origin_set = set_label, d$long)
  regs[[length(regs) + 1L]] <- regime_labels_w(o)
  w <- d$wide
  cat(sprintf("%s (%s) NIR err %7.2f  miss %7.2f  T1 %5.2f  T1b %6.2f  T3 %6.2f  T4 %6.2f  T5 %6.2f  T6 %6.2f  NIE err %7.2f  AR %5.2f  wage_flag %s  [%.1fs]\n",
              q[o], set_label, w$err_NIR, w$miss_NIR, w$T1_closure, w$T1b_closure, w$T3_closure, w$T4_closure,
              w$T5_gdp_term, w$T6_anchor_term, w$err_NIE, w$T7_ar_share_of_NIE_error, w$wage_flagged,
              proc.time()[["elapsed"]] - t0))
}
wide_df <- do.call(rbind, wide)
long_df <- do.call(rbind, long)
reg_df <- do.call(rbind, regs)
wide_df <- merge(wide_df, reg_df, by = c("origin", "origin_index"), sort = FALSE)
long_df <- merge(long_df, reg_df, by = c("origin", "origin_index"), sort = FALSE)
wide_df <- wide_df[order(wide_df$origin_index), ]
long_df <- long_df[order(long_df$origin_index, long_df$component), ]
wide_df$window_quarters <- WIN; long_df$window_quarters <- WIN
wide_df$label_note <- "DIAGNOSTIC REPLAY, W=20 (not the frozen W=32 specification)"
long_df$label_note <- wide_df$label_note[1]
write.csv(long_df, file.path(E, "origin_error_decomposition_extended.csv"), row.names = FALSE)
write.csv(wide_df, file.path(E, "origin_findings_extended.csv"), row.names = FALSE)
cat("Rows long:", nrow(long_df), " wide:", nrow(wide_df), " origins:", length(ORIGINS), "\n")

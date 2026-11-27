# 03_regime_summary.R -- counts and sizes of each pre-registered finding by regime level (REGIMES.md).
# Reads origin_findings.csv (from 02_decompose.R) and writes regime_summary.csv.
# Run from repo root: Rscript --vanilla research_regimes_20261126/training_diagnosis/scripts/03_regime_summary.R

OUT_DIR <- "research_regimes_20261126/training_diagnosis"
w <- read.csv(file.path(OUT_DIR, "origin_findings.csv"), stringsAsFactors = FALSE)
w$T8_gap <- w$T8_comp_share_real - w$T8_comp_share_model
w$ratio_stable <- abs(w$miss_NIR) >= 2          # post-hoc robustness: ratio tests unstable when |miss| < 2 bn
w$T2_top_line <- factor(w$T2_top_line, levels = c("A220", "C888", "C886", "Other"))

AXES <- list(
  origin_observable = c(RATE = "RATE_O", EQUITY = "EQ_O", BALANCE_SHEET = "BS_O", CYCLE = "CYC_O"),
  realized_hindsight = c(RATE = "RATE_R", EQUITY = "EQ_R", BALANCE_SHEET = "BS_R", CYCLE = "CYC_R")
)

# Test table: id, label, logical hold column (or NULL), numeric metric column, metric label
TESTS <- data.frame(
  id = c("T1", "T1b", "T2_A220", "T2_C888", "T2_C886", "T2_Other", "T3", "T4", "T4b", "T5", "T5b", "T6", "T7", "T8", "T9"),
  label = c("balance-sheet scale closes >=25% of NIR miss (realized assets)",
            "balance-sheet scale closes >=25% (trailing-growth assets, origin-observable)",
            "largest NIR line vs flat base = A220 (trading)",
            "largest NIR line vs flat base = C888",
            "largest NIR line vs flat base = C886 (brokerage)",
            "largest NIR line vs flat base = other lines",
            "structure dominates: |realized-input closure| < 0.50",
            "realized equity closes >=10% of NIR miss (hindsight)",
            "trailing-mean equity path closes >=10% of NIR miss (origin-observable)",
            "GDP term harmful (dropping it reduces |NIR error|)",
            "both fitted GDP coefficients negative",
            "anchor harmful (dropping it reduces |NIR error|)",
            "AR-compact path >= 50% of NIE error",
            "compensation tracks revenue (ratio within 0.05 AND bridge beats AR path)",
            "net NII small vs gross lines (|NII err| < 0.25 max gross err)"),
  hold_col = c("T1_hold", "T1b_hold", "T2_A220", "T2_C888", "T2_C886", "T2_Other", "T3_hold_structure", "T4_hold",
               "T4b_hold", "T5_harmful", "T5b_hold_both_negative", "T6_harmful", "T7_hold", "T8_hold", "T9_hold_net_small"),
  metric_col = c("T1_closure", "T1b_closure", NA, NA, NA, NA, "T3_closure", "T4_closure", "T4b_closure", "T5_gdp_term",
                 NA, "T6_anchor_term", "T7_ar_share_of_NIE_error", "T8_gap", NA),
  metric_label = c("closure share", "closure share", "", "", "", "", "closure share", "closure share", "closure share",
                   "GDP contribution, bn (9q)", "", "anchor contribution, bn (9q)", "AR share of NIE error", "comp ratio minus model share", ""),
  stringsAsFactors = FALSE)

# Line hold for T2: top line equals the label
w$T2_A220 <- w$T2_top_line == "A220"; w$T2_C888 <- w$T2_top_line == "C888"
w$T2_C886 <- w$T2_top_line == "C886"; w$T2_Other <- w$T2_top_line == "Other"

summ <- list()
add_rows <- function(sub, basis, axis, level) {
  for (i in seq_len(nrow(TESTS))) {
    h <- as.logical(sub[[TESTS$hold_col[i]]])
    mc <- TESTS$metric_col[i]
    metric <- if (is.na(mc)) NA_real_ else median(sub[[mc]], na.rm = TRUE)
    hold_ge2 <- sum(h & sub$ratio_stable, na.rm = TRUE)
    summ[[length(summ) + 1L]] <<- data.frame(
      basis = basis, axis = axis, level = level, n_origins = nrow(sub), n_origins_miss_ge2bn = sum(sub$ratio_stable),
      test = TESTS$id[i], finding = TESTS$label[i], n_hold = sum(h, na.rm = TRUE),
      n_hold_miss_ge2bn = hold_ge2, median_metric = metric, metric = TESTS$metric_label[i],
      stringsAsFactors = FALSE)
  }
}

for (basis in names(AXES)) {
  add_rows(w, basis, "ALL", "all 20 origins")
  for (axis in names(AXES[[basis]])) {
    col <- AXES[[basis]][[axis]]
    for (lvl in sort(unique(w[[col]]))) {
      sub <- w[w[[col]] == lvl, ]
      add_rows(sub, basis, axis, lvl)
    }
  }
}
S <- do.call(rbind, summ)
write.csv(S, file.path(OUT_DIR, "regime_summary.csv"), row.names = FALSE)

# Print the regime counts and the headline tests
cnt <- do.call(rbind, lapply(names(AXES), function(b) do.call(rbind, lapply(names(AXES[[b]]), function(a) {
  tb <- table(w[[AXES[[b]][[a]]]])
  data.frame(basis = b, axis = a, level = names(tb), n = as.integer(tb))
}))))
cat("Origins per regime level\n"); print(cnt, row.names = FALSE)
options(width = 220)
show <- subset(S, test %in% c("T1", "T1b", "T3", "T4", "T4b", "T5", "T6", "T7", "T8", "T9"))
show$cell <- sprintf("%d/%d (%d/%d>=2bn)", show$n_hold, show$n_origins, show$n_hold_miss_ge2bn, show$n_origins_miss_ge2bn)
cat("\nHolds / origins (all origins; >=2bn in brackets)\n")
tab <- reshape(show[, c("basis", "axis", "level", "test", "cell")], idvar = c("basis", "axis", "level"),
               timevar = "test", direction = "wide")
names(tab) <- sub("cell.", "", names(tab), fixed = TRUE)
print(tab, row.names = FALSE)
cat("\nWrote", file.path(OUT_DIR, "regime_summary.csv"), "rows:", nrow(S), "\n")

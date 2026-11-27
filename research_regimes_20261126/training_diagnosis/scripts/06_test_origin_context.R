# 06_test_origin_context.R -- where the 2024 Q2 origin sits among the training origins.
# Uses ONLY origin-observable information at 2024 Q2 (rows through 2024 Q2) and the frozen model's
# structural parts at that origin. No 2024 Q3+ outcome is read; realized labels are not computed here.
# Run from repo root: Rscript --vanilla research_regimes_20261126/training_diagnosis/scripts/06_test_origin_context.R

source("research_regimes_20261126/training_diagnosis/scripts/common.R")
OUT_DIR <- "research_regimes_20261126/training_diagnosis"
o <- 62L
idx <- o
lab <- data.frame(
  RATE_O = rate_level(short[o] - short[o - 4L]),
  EQ_O = equity_level(DJ[o] / DJ[o - 4L] - 1),
  BS_O = bs_level(assets[o] / assets[o - 4L] - 1),
  CYC_O = cyc_level(as.numeric(tail(gdp[gdp$Vintage == q[o], "Real_GDP"], 1L) /
                                  tail(gdp[gdp$Vintage == q[o], "Real_GDP"], 5L)[1L] - 1)))
w <- read.csv(file.path(OUT_DIR, "origin_findings.csv"), stringsAsFactors = FALSE)
cat("2024 Q2 origin, origin-observable labels:\n"); print(lab, row.names = FALSE)
cat(sprintf("  raw values: 3M change %.2f pp; trailing equity %.1f%%; trailing asset growth %.1f%%; trailing GDP growth %.2f%%\n",
            short[o] - short[o - 4L], 100 * (DJ[o] / DJ[o - 4L] - 1), 100 * (assets[o] / assets[o - 4L] - 1),
            100 * as.numeric(tail(gdp[gdp$Vintage == q[o], "Real_GDP"], 1L) / tail(gdp[gdp$Vintage == q[o], "Real_GDP"], 5L)[1L] - 1)))

cat("\nTraining origins sharing each origin-observable level (n):\n")
for (ax in names(lab)) {
  n_same <- sum(w[[ax]] == lab[[ax]])
  cat(sprintf("  %-7s %-15s %2d of 20\n", ax, lab[[ax]], n_same))
}
same_rate_eq <- sum(w$RATE_O == lab$RATE_O & w$EQ_O == lab$EQ_O)
cat(sprintf("  RATE_O and EQ_O jointly (%s, %s): %d origins\n", lab$RATE_O, lab$EQ_O, same_rate_eq))

# Frozen structural parts at 2024 Q2 (9-quarter sums of forecast contributions from the origin; no outcome)
fin <- run_origin(o, target_dates = seq(as.Date("2024-10-01"), by = "quarter", length.out = 9L) - 1L,
                  origin_controls = as_of_controls(o))
mean8 <- mean(tail(bank$NIR[seq_len(o)], 8L))
cat("\nFrozen structure at the 2024 Q2 origin (9-quarter sums, bn), origin-observable only:\n")
cat(sprintf("  NIR origin %.2f ; 8-quarter mean %.2f ; anchor (4.5 x (mean8 - origin)) = %.2f\n",
            bank$NIR[o], mean8, 4.5 * (mean8 - bank$NIR[o])))
cat(sprintf("  frozen forecast NIR 9q sum %.2f ; NIE 9q sum %.2f ; NII 9q sum %.2f\n",
            sum(fin$NIR), sum(fin$NIE), sum(fin$NII)))
cat(sprintf("  fitted GDP coefficients at origin: 2%%-spec %.4f, Hamilton %.4f\n",
            fin$nir_betas[["2% gap change"]][["GDP"]], fin$nir_betas[["Hamilton"]][["GDP"]]))
cat(sprintf("  compensation share (model, mean over horizon) %.3f\n", mean(fin$share)))
cat("\nTraining distribution for comparison (20 origins): anchor median ", round(median(w$T6_anchor_term), 2),
    "; GDP term median ", round(median(w$T5_gdp_term), 2),
    "; compensation share (model) median ", round(median(w$T8_comp_share_model), 3), "\n", sep = "")

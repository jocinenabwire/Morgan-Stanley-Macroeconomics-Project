# 04_predictability.R -- do origin-observable regime variables predict the realized effects?
# Medians by regime for the key sizes, and rank correlations between origin-observable variables and
# the realized (hindsight) effects. Descriptive: 20 overlapping origins, not a significance test.
# Run from repo root: Rscript --vanilla research_regimes_20261126/training_diagnosis/scripts/04_predictability.R

source("research_regimes_20261126/training_diagnosis/scripts/common.R")  # for origin-level inputs
OUT_DIR <- "research_regimes_20261126/training_diagnosis"
w <- read.csv(file.path(OUT_DIR, "origin_findings.csv"), stringsAsFactors = FALSE)
w$T8_gap <- w$T8_comp_share_real - w$T8_comp_share_model

# origin-observable scalars (computed from data through o only)
o_idx <- w$origin_index
trail_bs <- sapply(o_idx, function(o) assets[o] / assets[o - 4L] - 1)
trail_eq <- sapply(o_idx, function(o) DJ[o] / DJ[o - 4L] - 1)
trail_rate <- sapply(o_idx, function(o) short[o] - short[o - 4L])
trail_eq_qmean <- sapply(o_idx, function(o) mean(equity[(o - 3L):o]))
real_bs <- sapply(o_idx, function(o) (assets[o + 9L] / assets[o])^(4 / 9) - 1)
real_eq <- sapply(o_idx, function(o) (DJ[o + 9L] / DJ[o])^(4 / 9) - 1)
real_rate <- sapply(o_idx, function(o) mean(short[o + 1:9]) - short[o])

sp <- function(x, y) suppressWarnings(cor(rank(x), rank(y), use = "complete.obs"))
cat("Spearman rank correlations across 20 origins (descriptive)\n")
cat(sprintf("  trailing asset growth vs realized annualized asset growth:      %6.2f\n", sp(trail_bs, real_bs)))
cat(sprintf("  trailing asset growth vs T1 scale closure (realized assets):   %6.2f\n", sp(trail_bs, w$T1_closure)))
cat(sprintf("  trailing asset growth vs T1b closure (trailing-growth assets):  %6.2f\n", sp(trail_bs, w$T1b_closure)))
cat(sprintf("  trailing equity return vs realized equity return (annualized):  %6.2f\n", sp(trail_eq, real_eq)))
cat(sprintf("  realized equity return vs T4 realized-equity closure:           %6.2f\n", sp(real_eq, w$T4_closure)))
cat(sprintf("  trailing equity return vs T4b trailing-mean equity closure:     %6.2f\n", sp(trail_eq, w$T4b_closure)))
cat(sprintf("  trailing mean quarterly equity vs NIR equity beta (2pct):      %6.2f\n", sp(trail_eq_qmean, w$beta_equity_2pct)))
cat(sprintf("  realized equity return vs NIR equity beta (2pct):              %6.2f\n", sp(real_eq, w$beta_equity_2pct)))
cat(sprintf("  trailing rate change vs NIR error (miss sign):                  %6.2f\n", sp(trail_rate, w$err_NIR)))
cat(sprintf("  realized rate change vs NIR error:                              %6.2f\n", sp(real_rate, w$err_NIR)))
cat(sprintf("  trailing asset growth vs NIR error (F - A):                     %6.2f\n", sp(trail_bs, w$err_NIR)))
cat(sprintf("  realized asset growth vs NIR error (F - A):                     %6.2f\n", sp(real_bs, w$err_NIR)))

cat("\nSigns: equity beta (2pct spec) by origin, NIR equation\n")
print(data.frame(origin = w$origin, beta_eq = round(w$beta_equity_2pct, 3), trail_eq = round(trail_eq, 3),
                 real_eq = round(real_eq, 3), T4_closure = round(w$T4_closure, 2)), row.names = FALSE)

cat("\nMedians of key sizes by origin-observable regime (origins at level)\n")
med <- function(x) round(median(x), 3)
for (ax in c("RATE_O", "EQ_O", "BS_O", "CYC_O")) {
  for (lvl in sort(unique(w[[ax]]))) {
    s <- w[[ax]] == lvl
    cat(sprintf("  %-7s %-15s n=%2d | NIR err med %6.2f | T1 closure med %5.2f | T3 closure med %5.2f | T4 closure med %5.2f | GDP term med %5.2f | anchor med %5.2f | AR share med %5.2f | comp gap med %5.3f\n",
                ax, lvl, sum(s), med(w$err_NIR[s]), med(w$T1_closure[s]), med(w$T3_closure[s]), med(w$T4_closure[s]),
                med(w$T5_gdp_term[s]), med(w$T6_anchor_term[s]), med(w$T7_ar_share_of_NIE_error[s]), med(w$T8_gap[s])))
  }
}
cat("\nMedians of key sizes by realized (hindsight) regime\n")
for (ax in c("RATE_R", "EQ_R", "BS_R", "CYC_R")) {
  for (lvl in sort(unique(w[[ax]]))) {
    s <- w[[ax]] == lvl
    cat(sprintf("  %-7s %-15s n=%2d | NIR err med %6.2f | T1 closure med %5.2f | T3 closure med %5.2f | T4 closure med %5.2f | GDP term med %5.2f | anchor med %5.2f | AR share med %5.2f | comp gap med %5.3f\n",
                ax, lvl, sum(s), med(w$err_NIR[s]), med(w$T1_closure[s]), med(w$T3_closure[s]), med(w$T4_closure[s]),
                med(w$T5_gdp_term[s]), med(w$T6_anchor_term[s]), med(w$T7_ar_share_of_NIE_error[s]), med(w$T8_gap[s])))
  }
}
cat("\nAll 20: median NIR error", med(w$err_NIR), " median NIE error", med(w$err_NIE),
    " share of origins with NIR error of the same sign as frozen under-forecast (err<0):", mean(w$err_NIR < 0), "\n")
cat("Median T1 closure all 20:", med(w$T1_closure), " (>=2bn only:", med(w$T1_closure[abs(w$miss_NIR) >= 2]), ")\n")
cat("Median T3 closure all 20:", med(w$T3_closure), "\n")

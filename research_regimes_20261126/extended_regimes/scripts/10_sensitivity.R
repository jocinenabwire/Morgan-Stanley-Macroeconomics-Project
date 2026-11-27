# 10_sensitivity.R -- sensitivity checks named in PREREGISTRATION.md section 8 (not part of the decision):
#   (a) the 30-origin set without the two flagged origins (2014 Q2, 2014 Q3: no as-of wage vintage);
#   (b) small-miss instability: origins with |NIR miss| < 2 bn, and the T1 test on the >= 2 bn subset;
#   (c) the asset-path rules on the 30-origin set, and the split of R1 (halved) by origin set and lead.
# Writes sensitivity_extended.txt. Run from the repository root:
#   Rscript --vanilla research_regimes_20261126/extended_regimes/scripts/10_sensitivity.R

E <- "research_regimes_20261126/extended_regimes"
out <- character(); say <- function(...) { s <- paste0(...); cat(s, "\n"); out <<- c(out, s) }
w <- read.csv(file.path(E, "origin_findings_extended.csv"))
s <- read.csv(file.path(E, "asset_path_scores.csv"))
lead <- read.csv(file.path(E, "asset_path_origin_lead_detail.csv"))
FLAG <- w$origin[w$wage_flagged]
say("flagged origins (wages from latest vintage): ", paste(FLAG, collapse = ", "))

# (b) small-miss instability
small <- abs(w$miss_NIR) < 2
say("origins with |NIR miss| < 2 bn: ", sum(small), " of ", nrow(w), " (", paste(w$origin[small], collapse = ", "), ")")
say(sprintf("T1 closure, all 32: holds %d/32 (median %.2f); on the >= 2 bn subset (%d origins): holds %d/%d (median %.2f)",
            sum(w$T1_hold), median(w$T1_closure), sum(!small), sum(w$T1_hold[!small]), sum(!small),
            median(w$T1_closure[!small])))
say(sprintf("T1b closure on the >= 2 bn subset: holds %d/%d", sum(w$T1b_hold[!small]), sum(!small)))

# (a) 30-origin set without flagged origins: overall holds for the pre-registered tests
keep <- !(w$origin %in% FLAG)
say(sprintf("\nOverall holds, 30 origins without flagged: T1 %d/30, T1b %d/30, T3 %d/30, T4 %d/30, T4b %d/30, T5 %d/30 harmful, T5b %d/30, T6 %d/30 harmful, T7 %d/30, T8 %d/30, T9 %d/30",
            sum(w$T1_hold[keep]), sum(w$T1b_hold[keep]), sum(w$T3_hold_structure[keep]), sum(w$T4_hold[keep]),
            sum(w$T4b_hold[keep]), sum(w$T5_harmful[keep]), sum(w$T5b_hold_both_negative[keep]),
            sum(w$T6_harmful[keep]), sum(w$T7_hold[keep]), sum(w$T8_hold[keep]), sum(w$T9_hold_net_small[keep])))

# (c) asset-path verdicts on 30 origins, by rule, with the same criteria as section 7
f <- s[s$rule == "R0_flat" & !(s$origin %in% FLAG), ]
regimes <- w[keep, ]
groups <- list()
for (ax in c("RATE_O", "EQ_O", "BS_O", "CYC_O", "ZERO_O", "HIKE_CAL")) for (lv in unique(regimes[[ax]])) {
  mem <- regimes$origin[regimes[[ax]] == lv]; if (length(mem) >= 3L) groups[[length(groups) + 1L]] <- mem }
say(sprintf("\nAsset-path rules on 30 origins (groups tested: %d):", length(groups)))
for (r in setdiff(unique(s$rule), "HS_oracle_realized_assets")) {
  x <- s[s$rule == r & !(s$origin %in% FLAG), ]
  overall <- mean(x$nir_mae) < mean(f$nir_mae)
  gb <- sum(sapply(groups, function(m) mean(x$nir_mae[x$origin %in% m]) < mean(f$nir_mae[f$origin %in% m])))
  wins <- sum(x$win_vs_flat); share <- wins / nrow(x)
  verdict <- overall && gb >= 2 && share >= 0.6
  say(sprintf("  %-20s NIR MAE %.3f vs flat %.3f (%+.1f%%), groups beating flat %d, wins %d/30, verdict on 30: %s",
              r, mean(x$nir_mae), mean(f$nir_mae), 100 * (mean(x$nir_mae) / mean(f$nir_mae) - 1), gb, wins,
              ifelse(verdict, "USABLE", "NOT USABLE")))
}

# split of R1 (halved) by origin set and by lead, from the full 32-origin run
mae_by_lead <- aggregate(abs(nir_error) ~ rule + lead, data = lead, FUN = mean)
names(mae_by_lead)[3] <- "nir_mae"
a <- mae_by_lead[mae_by_lead$rule == "R1_med4_half", ]
b <- mae_by_lead[mae_by_lead$rule == "R0_flat", ]
stopifnot(identical(a$lead, b$lead))
say("R1 (4q median, halved) minus flat, NIR MAE by lead, 32 origins (bn; negative = R1 better): ",
    paste(sprintf("h%d %+.3f", a$lead, a$nir_mae - b$nir_mae), collapse = ", "))
writeLines(out, file.path(E, "sensitivity_extended.txt"))
cat("written sensitivity_extended.txt\n")

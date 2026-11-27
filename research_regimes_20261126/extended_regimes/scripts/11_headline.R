# 11_headline.R -- headline numbers for EXTENDED_REGIMES.md, written to headline_numbers_extended.txt.
# Run from the repository root:
#   Rscript --vanilla research_regimes_20261126/extended_regimes/scripts/11_headline.R

E <- "research_regimes_20261126/extended_regimes"
w <- read.csv(file.path(E, "origin_findings_extended.csv"))
w32 <- read.csv("research_regimes_20261126/training_diagnosis/origin_findings.csv")
out <- character(); say <- function(...) { s <- paste0(...); cat(s, "\n"); out <<- c(out, s) }
sets <- list(all32 = w, orig20 = w[w$origin_set == "original20", ], new12 = w[w$origin_set == "new12", ])

for (nm in names(sets)) {
  d <- sets[[nm]]
  comp_gap <- d$T8_comp_share_real - d$T8_comp_share_model
  say(sprintf("[%s] n=%d | NIR err (fcst-act) under-forecast in %d/%d | sum |NIR err| %.1f bn | median NIR err %.2f",
              nm, nrow(d), sum(d$err_NIR < 0), nrow(d), sum(abs(d$err_NIR)), median(d$err_NIR)))
  say(sprintf("   T1 closure median %.2f (holds %d/%d) | T1b median %.2f (holds %d/%d) | T4 median %.2f | T4b median %.2f",
              median(d$T1_closure), sum(d$T1_hold), nrow(d), median(d$T1b_closure), sum(d$T1b_hold), nrow(d),
              median(d$T4_closure), median(d$T4b_closure)))
  say(sprintf("   comp gap (real - model) median %+.3f, range [%+.3f, %+.3f], within 0.05: %d/%d",
              median(comp_gap), min(comp_gap), max(comp_gap), sum(abs(comp_gap) <= 0.05), nrow(d)))
  say(sprintf("   T7 AR share median %.2f (>=0.5 in %d/%d) | T5 GDP harmful %d/%d | T6 anchor harmful %d/%d | T8c bridge-only better %d/%d",
              median(d$T7_ar_share_of_NIE_error), sum(d$T7_hold), nrow(d), sum(d$T5_harmful), nrow(d),
              sum(d$T6_harmful), nrow(d), sum(d$T8c_hold_bridge_only_better), nrow(d)))
  big <- d[which.max(abs(d$err_NIR)), ]
  say(sprintf("   largest |NIR err|: %s %.2f (miss %.2f)", big$origin, big$err_NIR, big$miss_NIR))
}

# window sensitivity on the original 20: frozen W=32 vs replay W=20
o20 <- w[w$origin_set == "original20", ]
o32 <- w32[w32$origin_index %in% o20$origin_index, ]
o32 <- o32[order(o32$origin_index), ]; o20 <- o20[order(o20$origin_index), ]
stopifnot(identical(o20$origin, o32$origin))
say(sprintf("\nWindow sensitivity, original 20 (W=32 frozen vs W=20 replay): sum |NIR err| %.1f vs %.1f; sign of NIR err changed in %d/20 origins; |err| changed by more than 5 bn in %d/20",
            sum(abs(o32$err_NIR)), sum(abs(o20$err_NIR)), sum(sign(o32$err_NIR) != sign(o20$err_NIR)),
            sum(abs(o20$err_NIR - o32$err_NIR) > 5)))
say(sprintf("   T1 holds W=32 %d/20 vs W=20 %d/20 | T4 %d/20 vs %d/20 | T5 harmful %d/20 vs %d/20 | T6 harmful %d/20 vs %d/20",
            sum(o32$T1_hold), sum(o20$T1_hold), sum(o32$T4_hold), sum(o20$T4_hold), sum(o32$T5_harmful), sum(o20$T5_harmful),
            sum(o32$T6_harmful), sum(o20$T6_harmful)))
say(sprintf("   GDP coef negative both specs W=32 %d/20 vs W=20 %d/20",
            sum(o32$T5b_hold_both_negative), sum(o20$T5b_hold_both_negative)))
writeLines(out, file.path(E, "headline_numbers_extended.txt"))

# 06_reproduce_ext.R -- reproduction checks for the window-parameterised engine at win = 32 (the frozen spec).
# Pre-registered tolerance 1e-8 (PREREGISTRATION.md section 6). Writes reproduction_checks.txt.
#
# Run from the repository root:
#   Rscript --vanilla research_regimes_20261126/extended_regimes/scripts/06_reproduce_ext.R

source("research_regimes_20261126/extended_regimes/scripts/05_ext_engine.R")
out_txt <- file.path(E, "reproduction_checks.txt")
lines_out <- character()
say <- function(...) { s <- paste0(...); cat(s, "\n"); lines_out <<- c(lines_out, s) }

ORIG <- 34:53
WIN_FROZEN <- 32L
TOL <- 1e-8

# (1) forecast reproduction vs the frozen forecast file ("As-of credit and labor", 20 origins x 9 leads)
frozen <- read.csv("research_training_20261122/followup/alfred_control_forecasts.csv")
frozen <- frozen[frozen$Model == "As-of credit and labor", ]
diffs <- c(NIR = 0, PPNR = 0)
for (o in ORIG) {
  r <- run_origin_w(o, list(), WIN_FROZEN)
  f <- frozen[frozen$Origin == q[o], ]
  f <- f[order(f$Lead), ]
  stopifnot(nrow(f) == 9L, identical(as.character(f$Target), q[o + f$Lead]))
  ppnr_hat <- r$NIR + r$NII - r$NIE
  diffs["NIR"] <- max(diffs["NIR"], max(abs(r$NIR - f$NIR)))
  diffs["PPNR"] <- max(diffs["PPNR"], max(abs(ppnr_hat - f$PPNR)))
}
say("(1) vs alfred_control_forecasts.csv (As-of credit and labor), 20 origins x 9 leads: max |NIR diff| = ",
    format(diffs[["NIR"]], scientific = TRUE), ", max |PPNR diff| = ", format(diffs[["PPNR"]], scientific = TRUE),
    " -> ", if (max(diffs) < TOL) "PASS" else "FAIL")

# (2) decomposition reproduction vs origin_findings.csv (wide) and origin_error_decomposition.csv (long)
find_old <- read.csv("research_regimes_20261126/training_diagnosis/origin_findings.csv")
long_old <- read.csv("research_regimes_20261126/training_diagnosis/origin_error_decomposition.csv")
wide_diff <- 0; wide_cols <- character(); long_diff <- 0; long_n <- 0L; flags <- character()
for (o in ORIG) {
  d <- decompose_origin_w(o, WIN_FROZEN)
  old <- find_old[find_old$origin_index == o, ]
  common_cols <- intersect(names(d$wide), names(old))
  common_cols <- setdiff(common_cols, c("origin", "origin_index", "T2_top_line"))
  for (cc in common_cols) {
    a <- d$wide[[cc]]; b <- old[[cc]]
    if (is.logical(b)) { flags <- c(flags, paste(q[o], cc, identical(as.logical(a), as.logical(b)))); next }
    wide_diff <- max(wide_diff, abs(as.numeric(a) - as.numeric(b)))
  }
  wide_cols <- union(wide_cols, common_cols)
  if (d$wide$T2_top_line != old$T2_top_line) flags <- c(flags, paste(q[o], "T2_top_line mismatch"))
  lo <- long_old[long_old$origin_index == o, ]
  m <- merge(d$long[, c("component", "piece", "value_bn")], lo[, c("component", "piece", "value_bn")],
             by = c("component", "piece"), suffixes = c("_new", "_old"))
  stopifnot(nrow(m) == nrow(lo))
  long_diff <- max(long_diff, max(abs(m$value_bn_new - m$value_bn_old)))
  long_n <- long_n + nrow(m)
}
bad_logical <- flags[grepl("FALSE$", flags)]
say("(2) decomposition vs origin_findings.csv: ", length(wide_cols), " shared columns, max |numeric diff| = ",
    format(wide_diff, scientific = TRUE), "; logical/label mismatches: ", length(bad_logical),
    " -> ", if (wide_diff < TOL && length(bad_logical) == 0L) "PASS" else "FAIL")
say("(2b) decomposition vs origin_error_decomposition.csv: ", long_n, " rows, max |value diff| = ",
    format(long_diff, scientific = TRUE), " -> ", if (long_diff < TOL) "PASS" else "FAIL")
if (length(bad_logical)) say("    mismatches: ", paste(bad_logical, collapse = "; "))

# (3) the new inputs do not change any value used at the 20 archived origins
say("(3) wage control flag at archived origins: ", paste(sapply(ORIG, function(o) attr(ext_controls(o), "wage_flagged")), collapse = ","),
    " (all FALSE expected)")
say("(4) Shapley efficiency is asserted inside shapley_values_w for NIR, NIE, II and IE at every origin (stopifnot).")

writeLines(c("Reproduction checks: window-parameterised engine at win = 32 vs the frozen specification",
             "Tolerance 1e-8 (PREREGISTRATION.md section 6).", "", lines_out), out_txt)
cat("written:", out_txt, "\n")

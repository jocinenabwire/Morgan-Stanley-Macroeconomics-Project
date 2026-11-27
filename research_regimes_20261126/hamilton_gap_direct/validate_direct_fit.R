# Code check (not a result): the direct fits in direct_lib.R agree with an independent lm() implementation
# that indexes gaps by quarter label, for a sample of origins, leads and specs (PREREGISTRATION section 9).
source("/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/research_regimes_20261126/hamilton_gap_direct/direct_lib.R")

indep <- function(o, h, tg, sp) {
  tt <- seq.int(max(o - 31L, 1L + h), o)
  ss <- tt - h
  G <- gap_series(o)$G
  gl <- function(j) G[match(q[j], all_labels)]        # label-based lookup, j in 1..62 only
  y <- ratio[[tg]]
  dat <- data.frame(y = y[tt], ys = y[ss])
  newd <- data.frame(ys = y[o])
  if (sp == "G1") {
    dat$g <- gl(ss - 1L); newd$g <- gl(o - 1L)
  } else if (sp == "G4") {
    dat$g <- rowMeans(sapply(1:4, function(j) gl(ss - j)))
    newd$g <- mean(sapply(1:4, function(j) gl(o - j)))
  }
  f <- if (sp == "S0") lm(y ~ ys, dat) else lm(y ~ g + ys, dat)
  list(lm = unname(predict(f, newd)), direct = direct_fit(o, h, y, G, sp)$yhat)
}

cases <- expand.grid(o = c(34L, 40L, 45L, 53L), h = c(1L, 5L, 9L), tg = c("R_NIR", "R_C888"),
                     sp = c("S0", "G1", "G4"), stringsAsFactors = FALSE)
res <- do.call(rbind, lapply(seq_len(nrow(cases)), function(i) {
  cs <- cases[i, ]
  # G4 at origin o needs firm indices o-4..o-1 >= 1 and pairs needing s-4 >= 1; skip cases outside the firm sample.
  tt <- seq.int(max(cs$o - 31L, 1L + cs$h), cs$o); ss <- tt - cs$h
  need <- if (cs$sp == "G4") min(ss) - 4L else if (cs$sp == "G1") min(ss) - 1L else min(ss)
  if (need < 1L || cs$o - 4L < 1L) return(data.frame(cs, lm = NA, direct = NA, abs_diff = NA, status = "skipped (outside firm sample)"))
  r <- indep(cs$o, cs$h, cs$tg, cs$sp)
  data.frame(cs, lm = r$lm, direct = r$direct, abs_diff = abs(r$lm - r$direct), status = "checked")
}))
print(res, row.names = FALSE)
checked <- res[res$status == "checked", ]
cat(sprintf("\nChecked %d of %d cases; max |direct - lm| = %.3g (ratio percent units)\n",
            nrow(checked), nrow(res), max(checked$abs_diff)))
stopifnot(nrow(checked) >= 10L, max(checked$abs_diff) < 1e-8)
cat("V6 independent cross-check passed.\n")

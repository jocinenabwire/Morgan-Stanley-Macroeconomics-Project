# Reconciliation numbers computed from the saved training forecasts (no new specifications).
f <- read.csv("forecasts_training_long.csv", stringsAsFactors = FALSE)
reg <- read.csv("regime_variables_by_origin.csv", stringsAsFactors = FALSE)
f$err <- f$dollar_abs_err
mae <- function(tgt, sp, lead, origins = NULL) {
  s <- f[f$target == tgt & f$spec == sp & f$lead %in% lead, ]
  if (!is.null(origins)) s <- s[s$origin_index %in% origins, ]
  aggregate(err ~ origin_index, data = s, FUN = mean)
}
cmp <- function(tgt, sp, base, lead, origins = NULL, label = "") {
  a <- mae(tgt, sp, lead, origins); b <- mae(tgt, base, lead, origins)
  m <- merge(a, b, by = "origin_index"); d <- m$err.x - m$err.y
  data.frame(check = label, target = tgt, spec = sp, base = base, leads = paste(range(lead), collapse = "-"),
             n_origins = nrow(m), mae_spec = mean(m$err.x), mae_base = mean(m$err.y),
             pct_change = 100 * (mean(m$err.x) / mean(m$err.y) - 1),
             origins_improved = sum(d < 0), origins_worse = sum(d > 0), stringsAsFactors = FALSE)
}
pre <- reg$origin_index[reg$origin_index <= 47]   # origins 2017Q2..2020Q3 (14 origins)
post <- reg$origin_index[reg$origin_index >= 48]  # origins 2020Q4..2022Q1 (6 origins)
rows <- list(
  cmp("T1_NIR_USD", "S1", "S0", 4, label = "C1: NIR, lead 4, lag-1 gap vs no gap"),
  cmp("T1_NIR_USD", "S1", "S0", 4, origins = pre, label = "C4 split: NIR lead 4, origins 2017Q2-2020Q3 (14)"),
  cmp("T1_NIR_USD", "S1", "S0", 4, origins = post, label = "C4 split: NIR lead 4, origins 2020Q4-2022Q1 (6)"),
  cmp("T1_NIR_USD", "S1", "S0", 1:9, origins = pre, label = "NIR all leads, origins 2017Q2-2020Q3 (14)"),
  cmp("T1_NIR_USD", "S1", "S0", 1:9, origins = post, label = "NIR all leads, origins 2020Q4-2022Q1 (6)"),
  cmp("T1_NIR_USD", "S1", "F_slot", 1:9, origins = pre, label = "NIR all leads vs frozen F, 2017Q2-2020Q3"),
  cmp("T1_NIR_USD", "S1", "F_slot", 1:9, origins = post, label = "NIR all leads vs frozen F, 2020Q4-2022Q1"),
  cmp("T1_NIR_USD", "S5", "S0", 4, label = "NIR lead 4, DL gap vs no gap"),
  cmp("T4_C888_TA", "S5", "S0", 4, label = "C2: C888 (IB line), lead 4, DL vs no gap"),
  cmp("T4_C888_TA", "S1", "S0", 4, label = "C2 check: C888, lead 4, lag-1 vs no gap"),
  cmp("T4_C888_TA", "S5", "S0", 1:9, label = "C888 all leads, DL vs no gap"),
  cmp("T4_C888_TA", "S5", "S0", 4, origins = pre, label = "C888 lead 4 DL, 2017Q2-2020Q3"),
  cmp("T4_C888_TA", "S5", "S0", 4, origins = post, label = "C888 lead 4 DL, 2020Q4-2022Q1")
)
out <- do.call(rbind, rows)
out[, c("mae_spec", "mae_base", "pct_change")] <- round(out[, c("mae_spec", "mae_base", "pct_change")], 4)
write.csv(out, "reconciliation_checks.csv", row.names = FALSE)
print(out, row.names = FALSE)
# Lead profile for NIR (all origins): MAE by lead for S0, S1, S5, F_slot.
prof <- sapply(c("S0", "S1", "S2", "S5", "F_slot"), function(sp) sapply(1:9, function(h) mean(mae("T1_NIR_USD", sp, h)$err)))
rownames(prof) <- paste0("lead", 1:9)
cat("\nNIR MAE by lead (bn), all 20 origins:\n"); print(round(prof, 3))

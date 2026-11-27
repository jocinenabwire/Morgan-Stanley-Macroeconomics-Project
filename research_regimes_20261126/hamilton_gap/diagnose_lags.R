# Diagnostic only (not a result): inspect the lag-k regressors and fitted betas at one origin.
source("/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/research_regimes_20261126/hamilton_gap/hamilton_gap_lib.R")
o <- 53L
gs <- gap_series(o)
rows <- tail(seq_len(o), 32L)
p_o <- match(q[o], all_labels)
pos_hist <- match(q[rows], all_labels)
cat("Gap at origin-1 and projected gaps (lead 1-9):\n")
print(round(gs$G[(p_o - 1L):(p_o + 9L)], 3))
cat("Sources:", gs$source[(p_o - 1L):(p_o + 9L)], "\n")
ctrl <- quarterly_controls(o)
for (sid in c("S0", "S1", "S2", "S4")) {
  sp <- specs[[sid]]
  gh <- if (sp$type == "none") NULL else gap_regressor(gs$G, pos_hist, sp)
  gf <- if (sp$type == "none") NULL else gap_regressor(gs$G, p_o + 1:9, sp)
  f <- forecast_target(NIR[seq_len(o)], equity[seq_len(o)], ctrl, gh, gf)
  cat("\n", sid, "NIR forecast leads 1-9:", round(f, 3), "\n")
  if (!is.null(gh)) cat("  gap regressor hist range:", round(range(gh), 2), " future:", round(gf, 2), "\n")
}
cat("\nActual NIR, leads 1-9:", round(NIR[o + 1:9], 3), "\n")

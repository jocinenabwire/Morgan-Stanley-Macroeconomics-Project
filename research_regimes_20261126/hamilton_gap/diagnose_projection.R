# Diagnostic only (not a result): where do the projected Hamilton-gap spikes come from?
source("/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/research_regimes_20261126/hamilton_gap/hamilton_gap_lib.R")
for (o in c(34L, 45L, 53L)) {
  vin <- gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")]
  g <- 100 * log(vin$Real_GDP); n <- length(g)
  growth_hist <- diff(g)
  pg <- project(diff1(g), steps = horizon + 1L)
  lvl <- tail(g, 1) + cumsum(pg)
  cat("\nOrigin", q[o], " last vintage quarter", tail(vin$Quarter, 1), "\n")
  cat(" last 6 hist growth (pp):", round(tail(growth_hist, 6), 3), "\n")
  cat(" projected growth (pp), leads -1..9:", round(pg, 3), "\n")
  fit_coef <- lm.fit(ham_matrix(g)[12:n, ], g[12:n])$coefficients
  cat(" Hamilton coef (const, lag8..11):", round(fit_coef, 3), " sum lags:", round(sum(fit_coef[-1]), 3), "\n")
  fut <- gap_series(o)
  cat(" projected gap leads 1-9:", round(fut$G[match(tail(vin$Quarter,1), all_labels) + 1:9], 2), "\n")
}

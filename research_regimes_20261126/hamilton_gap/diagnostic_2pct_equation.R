# DIAGNOSTIC (not pre-registered, context only): score the frozen model's two halves on training origins.
# "2% gap change" and "Hamilton" are the two equations averaged into the frozen NIR slot (F).
source("/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/research_regimes_20261126/hamilton_gap/hamilton_gap_lib.R")
rows <- list()
for (o in 34:53) {
  r <- run_origin(o, date[o + seq_len(horizon)])
  tg <- o + seq_len(horizon)
  act <- NIR[tg]
  cands <- list(F_average = r$frozen$Forecast$NIR,
                two_pct_gap_only = r$proj_rev$Forecasts[["2% gap change"]],
                hamilton_only_S1 = r$proj_rev$Forecasts[["Hamilton"]],
                S0_no_gap = r$nir_hat$S0)
  for (nm in names(cands)) rows[[length(rows) + 1L]] <- data.frame(origin_index = o, model = nm, lead = seq_len(horizon),
                                                                   abs_err = abs(cands[[nm]] - act), stringsAsFactors = FALSE)
}
d <- do.call(rbind, rows)
agg <- function(leads) {
  s <- d[d$lead %in% leads, ]
  o <- aggregate(abs_err ~ origin_index + model, data = s, FUN = mean)
  o
}
o19 <- agg(1:9)
w <- reshape(o19, idvar = "origin_index", timevar = "model", direction = "wide")
cmp <- function(a, b) {
  dd <- w[[paste0("abs_err.", a)]] - w[[paste0("abs_err.", b)]]
  c(mean_a = mean(w[[paste0("abs_err.", a)]]), mean_b = mean(w[[paste0("abs_err.", b)]]),
    diff = mean(dd), improved = sum(dd < 0), worse = sum(dd > 0))
}
res <- rbind(
  "two_pct_gap_only vs S0"     = cmp("two_pct_gap_only", "S0_no_gap"),
  "F_average vs S0"            = cmp("F_average", "S0_no_gap"),
  "F_average vs two_pct_only"  = cmp("F_average", "two_pct_gap_only"),
  "hamilton_only_S1 vs S0"     = cmp("hamilton_only_S1", "S0_no_gap"),
  "hamilton_only_S1 vs F"      = cmp("hamilton_only_S1", "F_average"))
print(round(res, 4))
write.csv(data.frame(comparison = rownames(res), round(res, 6)), "diagnostic_2pct_equation.csv", row.names = FALSE)

# Controlled macro sensitivities from 2024 Q2. No future observed values.
source("research_training_20261122/followup/origin_model.R")
o <- 62L
targets <- seq(as.Date("2024-10-01"), by = "quarter", length.out = 9L) - 1L
as_of <- gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")]
gdp_adj <- project(diff1(100 * log(as_of$Real_GDP)), steps = 10L)
# Keep the GDP nowcast fixed; shift Q1–Q4 of the future economic path.
growth_shock <- function(pp) c(0, rep(pp / 4, 4L), rep(0, 5L))
cre_shock <- function(pct) diff(c(cre[o], cre[o] * (1 + pct * pmin(1, (1:9) / 4))))
scenarios <- list(
  "Historical model specification" = precompute(o, targets),
  "Rates +100 bp" = precompute(o, targets, short_path_shift = 1),
  "Rates -100 bp" = precompute(o, targets, short_path_shift = -1),
  "CRE +10% by Q4" = precompute(o, targets, cre_index_change = cre_shock(.10)),
  "CRE -10% by Q4" = precompute(o, targets, cre_index_change = cre_shock(-.10)),
  "GDP-linked scenario control" = precompute(o, targets, future_gdp_growth = gdp_adj),
  "GDP growth +2 pp for four quarters" = precompute(o, targets,
                                                    future_gdp_growth = gdp_adj + growth_shock(2)),
  "GDP growth -2 pp for four quarters" = precompute(o, targets,
                                                    future_gdp_growth = gdp_adj + growth_shock(-2))
)
paths <- do.call(rbind, lapply(names(scenarios), function(label) {
  p <- scenarios[[label]]$Forecast
  p$NII <- p$II - p$IE
  p$PPNR <- p$NII + p$NIR - p$NIE
  data.frame(Scenario = label, p)
}))
ref <- data.frame(Scenario = names(scenarios),
                  Control = c(rep("Historical model specification", 5L), rep("GDP-linked scenario control", 3L)))
components <- c("II", "IE", "NII", "NIR", "NIE", "PPNR")
summary <- aggregate(paths[components], list(Scenario = paths$Scenario), sum)
control <- summary[match(ref$Control, summary$Scenario), ]
cases <- summary[match(ref$Scenario, summary$Scenario), ]
delta <- data.frame(ref, cases[components] - control[components])
write.csv(paths, file.path(out, "scenario_response_2024Q2.csv"), row.names = FALSE)
write.csv(delta, file.path(out, "scenario_response_deltas_2024Q2.csv"), row.names = FALSE)
print(delta, row.names = FALSE, digits = 5)

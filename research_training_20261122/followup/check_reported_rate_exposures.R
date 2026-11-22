# Read public sensitivity disclosures as independent comparison points.
# Estimates use the historical 32-quarter company sample at each date.
source("research_training_20261122/followup/origin_model.R")
reported <- read.csv(file.path(out, "wm_rate_sensitivity_inputs.csv"))
net <- bank$II - bank$IE
margin <- 400 * net / assets
shock <- function(o, shift) {
  known <- seq_len(o)
  rates <- rep(short[o], 4L)
  full_curve <- cbind(Short = short[known], Term = term[known])
  future <- cbind(Short = pmax(0, rates + shift), Term = rep(term[o], 4L))
  gross <- function(outcome, denominator) {
    rate <- project_interest_ratio(400 * outcome[known] / denominator[known], full_curve, future, o)
    rate * denominator[o] / 400
  }
  from_margin <- net[o] + .25 * assets[o] / 400 * cumsum(project_margin_change(
    margin[known], short[known], term[known], future[, "Short"], future[, "Term"]))
  c(Damped_margin = sum(from_margin), Independent_gross = sum(
    gross(bank$II, assets) - gross(bank$IE, liabilities)))
}
report <- do.call(rbind, lapply(unique(reported$Quarter), function(origin) {
  o <- match(origin, q)
  stopifnot(!is.na(o), o >= 34L, o <= nrow(bank))
  all_shocks <- sapply(c(-1, 0, 1), function(x) shock(o, x))
  d <- data.frame(Quarter = origin, Method = rownames(all_shocks),
                  Up100_bn = all_shocks[, 3L] - all_shocks[, 2L],
                  Down100_bn = all_shocks[, 1L] - all_shocks[, 2L], row.names = NULL)
  d
}))
stopifnot(nrow(report) == 18L, all(is.finite(report$Up100_bn)), all(is.finite(report$Down100_bn)))
write.csv(report, file.path(out, "wm_rate_sensitivity_model_check.csv"), row.names = FALSE)
print(report, digits = 4, row.names = FALSE)

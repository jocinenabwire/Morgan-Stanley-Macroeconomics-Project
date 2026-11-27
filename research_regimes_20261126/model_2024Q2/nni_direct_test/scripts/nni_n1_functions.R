# nni_n1_functions.R -- N1: F's NIR forecasting call with the income series replaced by NNI = NIR - NIE.
# Sourced AFTER origin_model.R and alfred_control_inputs.R (which define precompute, bank, q, gdp, equity, ...).
# Changes nothing in the frozen files. Only one line differs from F's NIR call: the income argument.

NNI_hist <- bank$NIR - bank$NIE   # USD bn per quarter, 62 training quarters (identity of the 'bank' construction)

vintage_for <- function(o) {
  v <- gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")]
  stopifnot(nrow(v) >= 120L, tail(v$Quarter, 1L) == q[o - 1L])   # same two checks as precompute()
  v
}

# F's NIR call (origin_model.R:93) with income = NIR, returned as-is, for the reproduction check R1c.
nir_call_F <- function(o) {
  known <- seq_len(o)
  oc <- quarterly_controls(o)
  stopifnot(identical(names(oc), names(controls)), nrow(oc) == o)
  forecast_nir_from_gdp(bank$NIR[known], equity[known], oc, q[known], vintage_for(o), window = 32L,
                        future_equity_return = rep(0, 9L), nonnegative_gdp = FALSE, control_shifts = NULL)
}

# N1 (the only change: income = NNI). Returns the GDP-gap-average forecast of NNI, plus diagnostics.
n1_nni_forecast <- function(o) {
  known <- seq_len(o)
  oc <- quarterly_controls(o)
  stopifnot(identical(names(oc), names(controls)), nrow(oc) == o)
  rev <- forecast_nir_from_gdp(NNI_hist[known], equity[known], oc, q[known], vintage_for(o), window = 32L,
                               future_equity_return = rep(0, 9L), nonnegative_gdp = FALSE, control_shifts = NULL)
  list(fc = unname(rev$Forecasts[["GDP gap average"]]), GDP_weight = rev$GDP_weight)
}

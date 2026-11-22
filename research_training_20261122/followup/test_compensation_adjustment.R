# Test whether compensation moves toward a stable share of net revenue
# gradually, using a constrained error-correction-style equation.
source("research_training_20261122/followup/origin_model.R")
source(file.path(out, "alfred_control_inputs.R"))
revenue <- with(bank, NIR + II - IE)
comp_change <- diff1(comp)
revenue_change <- diff1(revenue)
other <- bank$NIE - comp
methods <- c("Current cost bridge", "Partial adjustment, 25% overlay",
             "Partial adjustment, 50% overlay", "Partial adjustment plus other costs")

cost <- function(o, future_revenue, seasonal_share, inflation_factor) {
  rows <- seq.int(o - 31L, o)
  past <- seq_len(o)
  share <- median((comp / revenue)[rows])
  gap <- comp[past] - share * revenue[past]
  x <- cbind(Previous_gap = lag1(gap)[rows], Revenue_change = revenue_change[rows])
  beta <- net_ridge(x, comp_change[rows])
  adjustment <- max(-.80, min(0, beta[2L]))
  revenue_response <- max(0, min(1, beta[3L]))
  level <- comp[o]
  changes <- diff(c(revenue[o], future_revenue))
  lagged_revenue <- head(c(revenue[o], future_revenue), -1L)
  comp_path <- vapply(seq_along(changes), function(h) {
    level <<- level + adjustment * (level - seasonal_share[h] * lagged_revenue[h]) +
      revenue_response * changes[h]
    level
  }, 0.0)
  list(Compensation = comp_path, Noncompensation = mean(tail(other[past], 4L)) * inflation_factor,
       Adjustment = adjustment, Revenue_response = revenue_response, Share = share)
}

inputs <- function(o) {
  targets <- o + 1:9
  base <- precompute(o, date[targets], origin_controls = quarterly_controls(o))
  f <- base$Forecast
  future_revenue <- with(f, II - IE + NIR)
  model <- cost(o, future_revenue, base$Compensation_share, base$Inflation_factor)
  operating_cost <- model$Compensation + model$Noncompensation
  incumbent_bridge <- base$Compensation_share * future_revenue + model$Noncompensation
  scores <- lapply(seq_along(methods), function(i) {
    expense <- switch(i, f$NIE, f$NIE + .25 * (operating_cost - incumbent_bridge),
                      .5 * f$NIE + .5 * operating_cost, operating_cost)
    data.frame(Origin = q[o], Target = q[targets], Lead = 1:9, Method = methods[i],
               Expense = expense, Expense_actual = bank$NIE[targets],
               PPNR = future_revenue - expense, PPNR_actual = train$PPNR[targets] / 1e6)
  })
  list(Forecasts = do.call(rbind, scores),
       Coefficients = data.frame(Origin = q[o], Adjustment = model$Adjustment,
                                 Revenue_response = model$Revenue_response, Long_run_share = model$Share))
}
results <- lapply(34:53, inputs)
f <- do.call(rbind, lapply(results, "[[", "Forecasts"))
coef <- do.call(rbind, lapply(results, "[[", "Coefficients"))
stopifnot(nrow(f) == 720L, max(f$Target) == "2024 Q2",
          all(is.finite(f$Expense)), min(f$Expense) > 0)
score <- function(d, scope) do.call(rbind, lapply(split(d, d$Method), function(m) {
  data.frame(Scope = scope, Method = m$Method[1L], Origins = length(unique(m$Origin)), Cells = nrow(m),
             Expense_MAPE = 100 * mean(abs(m$Expense / m$Expense_actual - 1)),
             Expense_MAE = mean(abs(m$Expense - m$Expense_actual)),
             PPNR_MAPE = 100 * mean(abs(m$PPNR / m$PPNR_actual - 1)),
             PPNR_MAE = mean(abs(m$PPNR - m$PPNR_actual)))
}))
scores <- rbind(score(f, "All 20"), score(subset(f, Lead >= 7L), "All 20 Q7–9"),
                score(subset(f, Origin >= "2020 Q3"), "Later seven"),
                score(subset(f, Origin >= "2020 Q3" & Lead >= 7L), "Later seven Q7–9"))
write.csv(f, file.path(out, "compensation_adjustment_forecasts.csv"), row.names = FALSE)
write.csv(scores, file.path(out, "compensation_adjustment_scores.csv"), row.names = FALSE)
write.csv(coef, file.path(out, "compensation_adjustment_coefficients.csv"), row.names = FALSE)
print(scores, digits = 4, row.names = FALSE)

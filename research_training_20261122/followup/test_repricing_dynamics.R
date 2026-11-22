# Compare a delayed response and asymmetric repricing on matched origins.
# Only the origin's short-rate projection enters the future regressors.
source("research_training_20261122/followup/origin_model.R")
source(file.path(out, "alfred_control_inputs.R"))

reference <- "Damped margin"
methods <- c(reference, "Delayed rate changes", "Separate rising and falling slopes")
net <- bank$II - bank$IE
margin <- 400 * net / assets
# Pre-2009 Treasury observations initialize the distributed lag while
# leaving all 32 firm regression rows available at the earliest origin.
historical_rates <- read.csv(file.path(root, "2025-Table_1A_Historic_Domestic.csv"),
                             nrows = 194L, check.names = FALSE)
first <- match(q[1L], historical_rates$Date)
prehistory <- historical_rates[seq.int(first - 4L, first - 1L), "3-month Treasury rate"]

rate_features <- function(changes, method) {
  switch(method,
    "Damped margin" = cbind(Rate = changes),
    "Delayed rate changes" = cbind(Rate = as.numeric(stats::filter(
      changes, c(.5, 1 / 6, 1 / 6, 1 / 6), sides = 1L))),
    "Separate rising and falling slopes" = cbind(Rate = changes, Asymmetry = abs(changes)))
}

project_net <- function(o, path, method) {
  known <- seq_len(o)
  rows <- tail(known, 32L)
  past_rate <- diff1(c(prehistory, short[known]))
  y <- diff1(margin[known])
  x <- cbind(Own = lag1(y), tail(rate_features(past_rate, method), o), Term = diff1(term[known]))
  stopifnot(all(is.finite(x[rows, , drop = FALSE])))
  beta <- net_ridge(x[rows, , drop = FALSE], y[rows])
  future_change <- diff(c(short[o], path))
  rate <- tail(rate_features(c(past_rate, future_change), method), length(path))
  stopifnot(all(is.finite(rate)))
  step <- tail(y, 1L)
  net[o] + .25 * assets[o] / 400 * cumsum(vapply(seq_along(path), function(h) {
    step <<- beta[1L] + max(-.9, min(.9, beta[2L])) * step +
      sum(rate[h, ] * beta[seq_len(ncol(rate)) + 2L])
    step
  }, 0.0))
}

classify <- function(change) ifelse(change >= .5, "Rising",
                                    ifelse(change <= -.5, "Falling", "Little change"))
score <- function(p, a) c(MAPE = 100 * mean(abs(p / a - 1)),
                          MAE = mean(abs(p - a)), Bias = mean(p - a))
forecast <- function(o) {
  targets <- o + 1:9
  base <- precompute(o, date[targets], origin_controls = quarterly_controls(o))
  actual <- train$PPNR[targets] / 1e6
  f <- base$Forecast
  origin_net <- f$II - f$IE
  stopifnot(max(abs(project_net(o, base$Rate, reference) - origin_net)) < 1e-11)
  do.call(rbind, lapply(c(methods, "Repeat origin net interest", "Repeat last PPNR"), function(id) {
    new_net <- switch(id, "Repeat origin net interest" = rep(net[o], 9L),
                      "Repeat last PPNR" = rep(net[o], 9L), project_net(o, base$Rate, id))
    n <- new_net - origin_net
    p <- with(f, II - IE + NIR - NIE) + n * (1 - .25 * base$Compensation_share)
    if (id == "Repeat last PPNR") p <- rep(train$PPNR[o] / 1e6, 9L)
    data.frame(Model = id, Origin = q[o], Target = q[targets], Lead = 1:9,
               Origin_regime = classify(short[o] - short[o - 4L]),
               Target_regime = classify(short[targets] - short[targets - 4L]),
               Net_interest = new_net, Net_actual = net[targets], PPNR = p, PPNR_actual = actual)
  }))
}
f <- do.call(rbind, lapply(34:53, forecast))
stopifnot(nrow(f) == 900L, max(f$Target) == "2024 Q2")
score_groups <- function(d, scope) {
  do.call(rbind, lapply(split(d, d$Model), function(m) {
    ni <- score(m$Net_interest, m$Net_actual)
    ppnr <- score(m$PPNR, m$PPNR_actual)
    data.frame(Scope = scope, Model = m$Model[1L], Origins = length(unique(m$Origin)),
               Cells = nrow(m), Distinct_targets = length(unique(m$Target)),
               Net_MAE = ni["MAE"], PPNR_MAPE = ppnr["MAPE"], PPNR_MAE = ppnr["MAE"],
               PPNR_Bias = ppnr["Bias"], row.names = NULL)
  }))
}
scores <- rbind(score_groups(f, "All 20"), score_groups(subset(f, Lead >= 7L), "All 20 Q7–9"),
                score_groups(subset(f, Origin >= "2020 Q3"), "Later seven"),
                score_groups(subset(f, Origin >= "2020 Q3" & Lead >= 7L), "Later seven Q7–9"))
for (field in c("Origin_regime", "Target_regime")) {
  for (regime in sort(unique(f[[field]]))) {
    scores <- rbind(scores, score_groups(f[f[[field]] == regime, ], paste(field, regime)))
  }
}

# The SEC disclosure covers Wealth Management. Use it as context for the
# consolidated FR Y-9C model's rate response from the same reporting date.
o <- nrow(bank)
targets <- seq(as.Date("2024-10-01"), by = "quarter", length.out = 9L) - 1L
base <- precompute(o, targets, origin_controls = quarterly_controls(o))
shock <- do.call(rbind, lapply(c(-2, -1, 1, 2), function(shift) {
  do.call(rbind, lapply(methods, function(id) {
    delta <- project_net(o, pmax(0, base$Rate + shift), id) - project_net(o, base$Rate, id)
    data.frame(Model = id, Shock_bp = 100 * shift, First_four_quarters_bn = sum(delta[1:4]),
               Nine_quarters_bn = sum(delta))
  }))
}))
wm <- data.frame(Model = "Reported Wealth Management sensitivity", Shock_bp = c(-200, -100, 100, 200),
                 First_four_quarters_bn = c(-1.048, -.494, .462, .869), Nine_quarters_bn = NA_real_)
shock <- rbind(shock, wm)
write.csv(f, file.path(out, "repricing_dynamics_forecasts.csv"), row.names = FALSE)
write.csv(scores, file.path(out, "repricing_dynamics_scores.csv"), row.names = FALSE)
write.csv(shock, file.path(out, "repricing_dynamics_shocks.csv"), row.names = FALSE)
print(subset(scores, Scope %in% c("All 20", "Later seven Q7–9")), digits = 4, row.names = FALSE)
print(shock, digits = 4, row.names = FALSE)

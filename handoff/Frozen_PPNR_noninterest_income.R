# Frozen NIR specification selected in the double-late training comparison.
# Coefficients are re-estimated at each origin. No model selection occurs here.

forecast_frozen_noninterest_income <- function(revenue, equity_level, cycle_history, horizon = 9L) {
  window <- 32L
  signals <- c("Credit_tightness", "Vacancies", "Wage_growth")
  stopifnot(length(revenue) == length(equity_level), length(revenue) >= window + 2L,
            nrow(cycle_history) == length(revenue) - 1L,
            all(signals %in% names(cycle_history)), horizon >= 1L)
  # The equity index is held at its origin level across the forecast.
  # The three cycle indicators are observed through the previous quarter.
  change <- c(NA_real_, diff(revenue))
  equity_return <- c(NA_real_, 100 * diff(log(equity_level)))
  lag_change <- c(NA_real_, head(change, -1L))
  lag_cycles <- rbind(rep(NA_real_, length(signals)), as.matrix(cycle_history[signals]))
  rows <- tail(seq_along(revenue), window)
  x <- cbind(Intercept = 1, Equity = equity_return[rows], Lag = lag_change[rows],
             lag_cycles[rows, , drop = FALSE])
  model <- stats::lm.fit(x, change[rows])
  b <- model$coefficients
  stopifnot(model$rank == ncol(x), all(is.finite(b)), abs(b[["Lag"]]) < 1)

  project_cycle <- function(history, p = 2L) {
    observed <- tail(history, window)
    center <- mean(observed)
    z <- embed(observed - center, p + 1L)
    fit <- stats::lm.fit(z[, -1L, drop = FALSE], z[, 1L])
    if (fit$rank != p || any(!is.finite(fit$coefficients))) {
      return(rep(tail(observed, 1L), horizon))
    }
    phi <- fit$coefficients
    if (p == 2L && any(Mod(polyroot(c(1, -phi))) <= 1 / .97)) {
      return(project_cycle(history, 1L))
    }
    if (p == 1L) phi <- max(-.93, min(.93, phi))
    state <- rev(tail(observed - center, p))
    path <- numeric(horizon)
    for (h in seq_len(horizon)) {
      path[h] <- sum(phi * state)
      state <- head(c(path[h], state), p)
    }
    center + path
  }
  future <- do.call(cbind, lapply(cycle_history[signals], project_cycle))
  impulses <- as.vector(b[["Intercept"]] + future %*% b[signals])
  previous <- tail(change, 1L)
  increments <- numeric(horizon)
  for (h in seq_len(horizon)) {
    previous <- impulses[h] + b[["Lag"]] * previous
    increments[h] <- previous
  }
  raw_forecast <- tail(revenue, 1L) + cumsum(increments)
  (raw_forecast + mean(tail(revenue, 8L))) / 2
}

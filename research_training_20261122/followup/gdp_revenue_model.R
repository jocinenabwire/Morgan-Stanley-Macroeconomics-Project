# GDP-gap revenue projection shared by the vintage test and final-origin forecast.
horizon <- 9L
lagged <- function(x, k) c(rep(NA_real_, k), head(x, -k))
diff1 <- function(x) x - lagged(x, 1L)
year_change <- function(x) x - lagged(x, 4L)

project <- function(x, steps = horizon, p = 2L) {
  observed <- tail(x, 32L)
  center <- mean(observed)
  z <- embed(observed - center, p + 1L)
  fit <- lm.fit(z[, -1L, drop = FALSE], z[, 1L])
  phi <- fit$coefficients
  if (fit$rank != p || any(!is.finite(phi))) return(rep(tail(observed, 1L), steps))
  if (p == 2L && any(Mod(polyroot(c(1, -phi))) <= 1 / .97)) return(project(x, steps, 1L))
  if (p == 1L) phi <- max(-.93, min(.93, phi))
  state <- rev(tail(observed - center, p))
  center + vapply(seq_len(steps), function(i) {
    next_value <- sum(phi * state)
    state <<- head(c(next_value, state), p)
    next_value
  }, 0.0)
}
ham_matrix <- function(x) cbind(1, lagged(x, 8L), lagged(x, 9L), lagged(x, 10L), lagged(x, 11L))
gdp_driver <- function(x, j, future_gdp_growth = NULL, steps = horizon) {
  g <- log(x)
  idx <- seq_along(g)
  slope <- log(1.02) / 4
  anchor <- lagged(as.numeric(stats::filter(g - slope * idx, rep(.025, 40L), sides = 1L)), 1L)
  trend_gap <- 100 * expm1(g - (anchor + slope * idx))
  trend_path <- year_change(c(trend_gap, project(trend_gap, steps = steps)))
  ham_x <- ham_matrix(100 * g)
  ham_fit <- function(i) {
    r <- seq.int(12L, i)
    coef <- lm.fit(ham_x[r, ], (100 * g)[r])$coefficients
    stopifnot(all(is.finite(coef)))
    coef
  }
  ham <- vapply(j, function(i) 100 * g[i] - sum(ham_x[i, ] * ham_fit(i - 1L)), 0.0)
  projected_growth <- project(diff1(100 * g), steps + 1L)
  if (!is.null(future_gdp_growth)) {
    stopifnot(length(future_gdp_growth) == steps + 1L, all(is.finite(future_gdp_growth)))
    projected_growth <- future_gdp_growth
  }
  future_log <- tail(100 * g, 1L) + cumsum(projected_growth)
  all_log <- c(100 * g, future_log)
  if (!is.null(future_gdp_growth)) {
    projected_idx <- length(g) + seq_len(steps)
    trend_reference <- tail(anchor + slope * idx, 1L) + slope * seq_len(steps)
    future_gap <- 100 * expm1(all_log[projected_idx] / 100 - trend_reference)
    trend_path <- year_change(c(trend_gap, future_gap))
  }
  ham_f <- (all_log - drop(ham_matrix(all_log) %*% ham_fit(length(g))))[
    length(g) + seq_len(steps)]
  list("2% gap change" = list(Historical = year_change(trend_gap)[j], Future = tail(trend_path, steps),
                             Latest = tail(year_change(trend_gap), 1L)),
       Hamilton = list(Historical = ham, Future = ham_f, Latest = tail(ham, 1L)))
}
forecast_nir_from_gdp <- function(income, equity_return, controls, firm_quarters, gdp, window = 32L,
                                  future_gdp_growth = NULL, nonnegative_gdp = FALSE,
                                  future_equity_return = rep(0, horizon), control_shifts = NULL) {
  o <- length(income)
  rows <- tail(seq_len(o), window)
  j <- match(firm_quarters[rows - 1L], gdp$Quarter)
  stopifnot(!anyNA(j), length(firm_quarters) == o, nrow(controls) == o,
            max(gdp$Quarter) < firm_quarters[o])
  steps <- length(future_equity_return)
  paths <- gdp_driver(gdp[[2L]], j, future_gdp_growth, steps)
  # Preserve the historical baseline's first four missing annual-change slots.
  paths[["2% gap change"]]$Historical[rows - 1L <= 4L] <- NA_real_
  dy <- diff1(income)
  hist <- cbind(Intercept = 1, Equity = equity_return[rows], Lag = lagged(dy, 1L)[rows],
                as.matrix(controls[rows - 1L, ]))
  projected_controls <- as.matrix(as.data.frame(lapply(controls[seq_len(o - 1L), ], project, steps = steps)))
  if (!is.null(control_shifts)) {
    stopifnot(identical(dim(control_shifts), dim(projected_controls)),
              identical(colnames(control_shifts), colnames(projected_controls)),
              all(is.finite(control_shifts)))
    projected_controls <- projected_controls + control_shifts
  }
  future <- cbind(Intercept = 1, Equity = future_equity_return, projected_controls)
  fitted <- lapply(paths, function(gdp_path) {
    x <- cbind(hist, GDP = gdp_path$Historical)
    valid <- complete.cases(x)
    stopifnot(sum(valid) >= window - 3L)
    beta <- lm.fit(x[valid, ], dy[rows][valid])$coefficients
    stopifnot(all(is.finite(beta)), abs(beta["Lag"]) < .95)
    if (nonnegative_gdp && beta[["GDP"]] < 0) {
      beta <- c(lm.fit(hist[valid, ], dy[rows][valid])$coefficients, GDP = 0)
      stopifnot(all(is.finite(beta)), abs(beta["Lag"]) < .95)
    }
    fx <- cbind(future, GDP = gdp_path$Future)
    force <- drop(fx %*% beta[colnames(fx)])
    last <- dy[o]
    increments <- vapply(force, function(f) {
      last <<- beta["Lag"] * last + f
      last
    }, 0.0)
    list(Forecast = (income[o] + cumsum(increments) + mean(tail(income, 8L))) / 2,
         GDP_weight = unname(beta[["GDP"]]))
  })
  forecasts <- lapply(fitted, `[[`, "Forecast")
  forecasts[["GDP gap average"]] <- (forecasts[[1L]] + forecasts[[2L]]) / 2
  list(Forecasts = forecasts, Latest = vapply(paths, function(p) p$Latest, 0.0),
       GDP_weight = vapply(fitted, `[[`, 0.0, "GDP_weight"))
}

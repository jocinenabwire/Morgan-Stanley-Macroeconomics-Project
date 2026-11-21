# Shared predictor paths for the training-only PPNR backtests.

read_ppnr_origin_sources <- function(quarters) {
  # The Fed file begins in 1976 Q1 and the Y-9C file in 2009 Q1.
  # Stop reading at the approved training cutoff in both files.
  macro <- read.csv("2025-Table_1A_Historic_Domestic.csv",
                    nrows = 194L, check.names = FALSE)
  balance <- read.csv("Morgan_Stanley_Balance_Sheet.csv",
                      nrows = 62L, check.names = FALSE)
  stopifnot(all(macro[["Scenario Name"]] == "Actual"),
            tail(macro$Date, 1L) == "2024 Q2",
            tail(balance$Date, 1L) == "2024 Q2")
  align <- function(x) {
    rows <- match(quarters, x$Date)
    stopifnot(!anyDuplicated(x$Date), !anyNA(rows))
    x[rows, , drop = FALSE]
  }
  list(Macroeconomic = align(macro), Balance = align(balance))
}

project_ppnr_levels <- function(history, steps, method, window_size) {
  stopifnot(method %in% c("AR1", "LastValue"), steps >= 0L)
  if (steps == 0L) return(numeric(0))
  history <- tail(history, window_size)
  if (length(history) < window_size || any(!is.finite(history))) {
    return(rep(NA_real_, steps))
  }
  previous <- tail(history, 1L)
  if (method == "LastValue" || stats::sd(history) < sqrt(.Machine$double.eps)) {
    return(rep(previous, steps))
  }
  fit <- stats::lm.fit(cbind(1, head(history, -1L)), tail(history, -1L))
  coefficients <- fit$coefficients
  if (any(!is.finite(coefficients))) return(rep(NA_real_, steps))
  path <- numeric(steps)
  for (h in seq_len(steps)) {
    path[h] <- coefficients[1L] + coefficients[2L] * previous
    previous <- path[h]
  }
  path
}

ppnr_transform_predictor <- function(levels, form) {
  switch(form,
         Level = levels,
         Difference = c(NA_real_, diff(levels)),
         LogGrowth = {
           log_levels <- rep(NA_real_, length(levels))
           positive <- is.finite(levels) & levels > 0
           log_levels[positive] <- log(levels[positive])
           c(NA_real_, 100 * diff(log_levels))
         },
         stop("Unknown predictor form: ", form))
}

# Return source dates t-1, t, t+1, ... so a change at t uses observed t-1 and t.
# Project only from source observations through forecast origin t.
build_ppnr_origin_paths <- function(raw_levels, origin_row, steps, method, window_size) {
  stopifnot(origin_row >= window_size, origin_row >= 2L,
            all(lengths(raw_levels) >= origin_row))
  lapply(raw_levels, function(levels) {
    history <- levels[seq_len(origin_row)]
    c(tail(history, 2L), project_ppnr_levels(history, steps, method, window_size))
  })
}

ppnr_future_feature <- function(source_path, form, horizon, lag_quarters) {
  stopifnot(lag_quarters %in% 0:1)
  indices <- 2L + seq_len(horizon) - lag_quarters
  stopifnot(max(indices) <= length(source_path))
  ppnr_transform_predictor(source_path, form)[indices]
}

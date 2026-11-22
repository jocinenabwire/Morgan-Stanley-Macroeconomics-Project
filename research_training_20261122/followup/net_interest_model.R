# Shared annualized interest-ratio forecasting functions.
diff1 <- function(x) c(NA_real_, diff(x))
lag1 <- function(x) c(NA_real_, head(x, -1L))
net_ridge <- function(x, y, lambda = .10) {
  x <- as.matrix(x)
  center <- colMeans(x)
  scl <- apply(x, 2L, sd)
  scl[scl < 1e-8] <- 1
  z <- cbind(1, sweep(sweep(x, 2L, center), 2L, scl, "/"))
  coef <- solve(crossprod(z) + diag(c(0, rep(lambda * nrow(z), ncol(x)))), crossprod(z, y))
  slopes <- drop(coef[-1L]) / scl
  c(coef[1L] - sum(center * slopes), slopes)
}

# An anchor matches the origin report, then applies only projected changes
# in the ratio. The fitted persistence governs the path of those changes.
project_interest_ratio <- function(ratio, history, future, o, estimate = net_ridge, window = 32L) {
  rows <- tail(seq_len(o), window)
  x <- cbind(Lag = lag1(ratio)[rows], history[rows, , drop = FALSE])
  fit <- estimate(x, ratio[rows])
  persistence <- min(.95, max(0, fit[2L]))
  displacement <- 0
  vapply(seq_len(nrow(future)), function(h) {
    movement <- sum(fit[-c(1L, 2L)] * (future[h, ] - history[o, ]))
    displacement <<- persistence * displacement + movement
    ratio[o] + displacement
  }, 0.0)
}

project_margin_change <- function(ratio, short, term, future_short, future_term,
                                  estimate = net_ridge, window = 32L) {
  change <- diff1(ratio)
  x <- cbind(Own = lag1(change), dShort = diff1(short), dTerm = diff1(term))
  rows <- tail(seq_along(ratio), window)
  fit <- estimate(x[rows, ], change[rows])
  ds <- diff(c(tail(short, 1L), future_short))
  dt <- diff(c(tail(term, 1L), future_term))
  stopifnot(length(ds) == length(dt))
  last <- tail(change, 1L)
  vapply(seq_along(ds), function(h) {
    last <<- fit[1L] + min(.9, max(-.9, fit[2L])) * last + fit[3L] * ds[h] + fit[4L] * dt[h]
    last
  }, 0.0)
}

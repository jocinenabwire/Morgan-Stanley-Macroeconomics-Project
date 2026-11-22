# Test an expense bridge and accounting-constrained projections on training.
out <- "research_training_20261122/followup"
quarter <- function(x) {
  d <- as.Date(x)
  paste(format(d, "%Y"), paste0("Q", (as.integer(format(d, "%m")) - 1L) %/% 3L + 1L))
}
d <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv", check.names = FALSE)
q <- quarter(d$Date)
stopifnot(identical(q[62L], "2024 Q2"), length(q) == 62L)
raw <- read.csv("y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv", nrows = length(q))
stopifnot(identical(q, quarter(raw$ReportDate)), all(raw$RSSD_ID == 2162966L))
macro <- read.csv("2025-Table_1A_Historic_Domestic.csv", nrows = 194L, check.names = FALSE)
macro <- macro[match(q, macro$Date), ]
b <- read.csv("Morgan_Stanley_Balance_Sheet.csv", nrows = length(q), check.names = FALSE)
stopifnot(identical(macro$Date, q), identical(b$Date, q), all(macro[["Scenario Name"]] == "Actual"))
assets <- b[["Total assets"]] / 1e6
short <- macro[["3-month Treasury rate"]]
vix <- log(macro[["Market Volatility Index (Level)"]])
bbb <- macro[["BBB corporate yield"]] - macro[["10-year Treasury yield"]]
equity <- macro[["Dow Jones Total Stock Market Index (Level)"]]
cpi <- macro[["CPI inflation rate"]]
x <- read.csv("results/ppnr_component_output_gaps_training/indicators.csv", check.names = FALSE)
stopifnot(identical(x$Quarter, q))
gdp <- x[["GDP gap vs 2% trend"]]
wages <- x[["Financial wage growth"]]
cols <- c(II = "Total interest income", IE = "Total interest expense",
          NIR = "Total noninterest income", NIE = "Total noninterest expense")
actual <- setNames(d[unname(cols)] / 1e6, names(cols))
actual$NII <- actual$II - actual$IE
actual$Net_Noninterest <- actual$NIR - actual$NIE
actual$PPNR <- actual$NII + actual$Net_Noninterest
stopifnot(max(abs(actual$PPNR - d$PPNR / 1e6)) < 1e-10)
comp <- raw$BHCK4135 / 1e6
comp <- ifelse(endsWith(q, "Q1"), comp, c(NA_real_, diff(comp)))
other_expense <- actual$NIE - comp
stopifnot(all(comp > 0), all(other_expense > 0))
ref_name <- "Hamilton / 2% GDP gap forecast average"
p <- read.csv("research_training_20261122/forecasts.csv")
net <- read.csv(file.path(out, "net_interest_forecasts.csv"))
stopifnot(max(p$Target) == "2024 Q2", max(net$Target) == "2024 Q2")
leads <- seq_len(9L)
s <- rbind(diag(4), c(1, -1, 0, 0), c(0, 0, 1, -1), c(1, -1, 1, -1))
rownames(s) <- names(actual)
colnames(s) <- names(cols)
lagged <- function(v, k = 1L) c(rep(NA_real_, k), head(v, -k))
lag_four_mean <- function(v) as.numeric(stats::filter(lagged(v), rep(.25, 4L), sides = 1L))
fits <- 0L
fit_ridge <- function(X, y, ridge = .12) {
  X <- as.matrix(X)
  center <- colMeans(X)
  scl <- apply(X, 2L, sd)
  scl[scl < 1e-8] <- 1
  z <- cbind(1, sweep(sweep(X, 2L, center), 2L, scl, "/"))
  coef <- solve(crossprod(z) + diag(c(0, rep(ridge * nrow(X), ncol(X)))), crossprod(z, y))
  beta <- drop(coef[-1L]) / scl
  fits <<- fits + 1L
  c(coef[1L] - sum(beta * center), beta)
}
forecast_ar <- function(z, o) {
  history <- tail(z[seq_len(o)], 32L)
  center <- mean(history)
  phi <- sum((head(history, -1L) - center) * (tail(history, -1L) - center)) /
    max(sum((head(history, -1L) - center) ^ 2), 1e-8)
  fits <<- fits + 1L
  center + min(.92, max(-.7, phi)) ^ leads * (z[o] - center)
}
forecast_ratio <- function(z, history, future, o, seasonal = FALSE) {
  rows <- seq.int(o - 31L, o)
  ratio <- z[seq_len(o)] / assets[seq_len(o)]
  same_q <- function(x) cbind(Q1 = endsWith(x, "Q1"), Q2 = endsWith(x, "Q2"), Q3 = endsWith(x, "Q3")) * 1
  if (seasonal) {
    history <- cbind(history, same_q(q[seq_len(o)]))
    future <- cbind(future, same_q(q[o + leads]))
  }
  h <- cbind(Lag4Mean = lag_four_mean(ratio), history)
  rows <- rows[complete.cases(h[rows, ])]
  stopifnot(length(rows) >= 28L)
  beta <- fit_ridge(h[rows, , drop = FALSE], ratio[rows])
  phi <- max(0, min(.93, beta[2L]))
  state <- tail(ratio, 4L)
  future_value <- vapply(leads, function(i) {
    next_ratio <- beta[1L] + phi * mean(state) + sum(future[i, ] * beta[-c(1L, 2L)])
    state <<- c(tail(state, 3L), next_ratio)
    next_ratio * assets[o]
  }, 0.0)
  future_value
}

one <- function(o) {
  targets <- o + leads
  idx <- seq_len(o)
  origin <- q[o]
  row <- function(model, components) {
    f <- as.matrix(components) %*% t(s)
    stopifnot(all(is.finite(f)), all(f[, c("II","IE","NIR","NIE")] > 0))
    do.call(rbind, lapply(names(actual), function(k) data.frame(
      Model = model, Series = k, Origin = origin, Target = q[targets], Lead = leads,
      Actual = actual[[k]][targets], Forecast = f[, k]
    )))
  }
  extract <- function(name, id) {
    z <- subset(p, Origin == origin & Model == name & Series == id)
    stopifnot(identical(z$Target, q[targets]), identical(z$Lead, leads))
    z$Forecast
  }
  reference <- as.data.frame(lapply(setNames(names(cols), names(cols)), function(k) extract(ref_name, k)))
  ni <- subset(net, Origin == origin & Model == "SPF short / 25% margin changes")
  stopifnot(identical(ni$Target, q[targets]), identical(ni$Lead, leads))
  moving <- reference
  moving$II <- ni$Forecast_II
  moving$IE <- ni$Forecast_IE

  # Operating cost proxy: median compensation/net revenue in recent quarters,
  # with a small calendar-quarter adjustment. Forecast revenue is used ahead.
  pct <- comp[idx] / (actual$NIR[idx] + actual$NII[idx])
  median_share <- median(tail(pct, 12L))
  seasonal_share <- vapply(targets, function(t) {
    last <- tail(which(substr(q[idx], 6L, 7L) == substr(q[t], 6L, 7L)), 4L)
    .7 * median_share + .3 * median(pct[last])
  }, 0.0)
  net_revenue <- moving$NIR + moving$II - moving$IE
  project_comp <- seasonal_share * net_revenue
  base_other <- mean(tail(other_expense[idx], 4L))
  annual_cpi <- pmax(0, pmin(8, forecast_ar(cpi, o))) / 100
  residual_inflation <- base_other * cumprod((1 + annual_cpi) ^ .25)
  compensation_only <- project_comp + base_other
  operating_expense <- project_comp + residual_inflation
  cost_full <- cost_blend <- moving
  cost_full$NIE <- operating_expense
  cost_blend$NIE <- .75 * reference$NIE + .25 * operating_expense

  # Single-firm analogues of the lagged-ratio structure in CLASS and Fed PPNR.
  # GDP is lagged by one quarter, and a constant curve/short-rate neutral path
  # and AR(1) macro estimates provide forecasts rather than realized inputs.
  short_path <- 2.5 + (short[o] - 2.5) * .85 ^ leads
  gdp_path <- forecast_ar(gdp, o - 1L)
  historical <- cbind(GDP = lagged(gdp)[idx], BBB_spread = bbb[idx], Short = short[idx])
  future <- cbind(GDP = gdp_path, BBB_spread = forecast_ar(bbb, o), Short = short_path)
  aggregate_ppnr <- forecast_ratio(actual$PPNR, historical, future, o)
  aggregate_noninterest <- forecast_ratio(actual$Net_Noninterest, historical, future, o, seasonal = TRUE)
  compensation_hist <- cbind(Wages = lagged(wages)[idx], VIX = vix[idx],
                             Equity = c(NA_real_, 100 * diff(log(equity)))[idx])
  compensation_future <- cbind(Wages = forecast_ar(wages, o - 1L), VIX = forecast_ar(vix, o),
                               Equity = rep(mean(tail(compensation_hist[, "Equity"], 32L)), 9L))
  compensation_ratio <- forecast_ratio(comp, compensation_hist, compensation_future, o, seasonal = TRUE)
  class_cost <- moving
  class_cost$NIE <- .75 * reference$NIE + .25 * (compensation_ratio + residual_inflation)
  reconcile_net <- moving
  target_net <- .75 * (moving$NIR - moving$NIE) + .25 * aggregate_noninterest
  midpoint <- (moving$NIR + moving$NIE) / 2
  reconcile_net$NIR <- midpoint + target_net / 2
  reconcile_net$NIE <- midpoint - target_net / 2

  # GLS projection inspired by MinT. Shrink the covariance proxy from
  # past persistence errors toward its diagonal to preserve invertibility.
  history_rows <- seq.int(o - 31L, o)
  errors <- apply(as.matrix(actual[history_rows, ]), 2L, diff)
  cov_proxy <- cov(errors)
  W <- .5 * cov_proxy + .5 * diag(diag(cov_proxy))
  invW <- solve(W)
  G <- solve(crossprod(s, invW %*% s), crossprod(s, invW))
  base_all <- cbind(as.matrix(moving), NII = moving$II - moving$IE,
                    Net_Noninterest = aggregate_noninterest, PPNR = aggregate_ppnr)
  gls <- base_all %*% t(G)
  damped_gls <- .75 * as.matrix(moving) + .25 * gls
  separate_comp <- moving
  separate_comp$NIE <- .75 * reference$NIE + .25 * compensation_only
  rbind(row("GDP-gap average / repeat rates", reference),
        row("GDP-gap average / damped margin", moving),
        row("Full compensation and inflation costs", cost_full),
        row("25% compensation and inflation costs", cost_blend),
        row("25% compensation cost alternative", separate_comp),
        row("25% scaled seasonal compensation", class_cost),
        row("25% direct net operating contribution", reconcile_net),
        row("GLS accounting reconciliation", gls),
        row("25% GLS accounting reconciliation", damped_gls))
}
f <- do.call(rbind, lapply(seq.int(34L, 53L), one))
stopifnot(!anyDuplicated(f[c("Model","Series","Origin","Lead")]), max(f$Target) == "2024 Q2")
f$Error <- f$Forecast - f$Actual
f$APE <- ifelse(abs(f$Actual) > 1e-8, 100 * abs(f$Error) / abs(f$Actual), NA_real_)
scopes <- list("All 20" = rep(TRUE, nrow(f)), "All 20 Q7–9" = f$Lead >= 7L,
               "Late seven" = f$Origin >= "2020 Q3",
               "Late seven Q7–9" = f$Origin >= "2020 Q3" & f$Lead >= 7L)
score <- do.call(rbind, lapply(names(scopes), function(k) {
  d <- f[scopes[[k]], ]
  do.call(rbind, lapply(split(d, list(d$Model, d$Series)), function(z) {
    data.frame(Group = k, Model = z$Model[1L], Series = z$Series[1L], Cells = nrow(z),
               MAPE = mean(z$APE, na.rm = TRUE), MAE = mean(abs(z$Error)), Bias = mean(z$Error))
  }))
}))
write.csv(f, file.path(out, "operating_margin_forecasts.csv"), row.names = FALSE)
write.csv(score, file.path(out, "operating_margin_scores.csv"), row.names = FALSE)
write.csv(data.frame(Fits = fits, Origins = 20L, End = "2024 Q2", Holdout_Used = FALSE),
          file.path(out, "operating_margin_run.csv"), row.names = FALSE)
z <- subset(score, Group == "All 20" & Series == "PPNR")
print(z[order(z$MAPE), c("Model","MAPE","MAE","Bias")], row.names = FALSE, digits = 5)

# common.R -- shared engine for the training-period diagnosis.
#
# Run from the repository root:  Rscript --vanilla research_regimes_20261126/training_diagnosis/scripts/<script>.R
#
# 1. Sources the frozen origin model UNCHANGED (research_training_20261122/followup/origin_model.R).
#    That file reads only the training rows (62 quarters, 2009 Q1 - 2024 Q2) into the objects used here.
# 2. Provides run_origin(): the same arithmetic as the frozen precompute(), with hooks that replace
#    the future input paths (equity, GDP growth, credit/vacancies/wages, CPI) with realized training values,
#    and exposes the NIR internals (term-by-term forcing, anchor, momentum) needed for the decomposition.
# 3. Nothing here writes to frozen files. Reproduction against the frozen outputs is checked in 01_reproduce.R.

stopifnot(file.exists("research_training_20261122/followup/origin_model.R"))
OUT_DIR <- "research_regimes_20261126/training_diagnosis"

suppressWarnings(source("research_training_20261122/followup/origin_model.R"))   # frozen data + frozen precompute()
source("research_training_20261122/followup/alfred_control_inputs.R")           # as-of controls (ALFRED vintages)

# ---- objects from the frozen code (training rows only, length 62) ---------------------------------
stopifnot(length(q) == 62L, tail(q, 1L) == "2024 Q2", length(assets) == 62L, length(short) == 62L)
DJ <- m[["Dow Jones Total Stock Market Index (Level)"]]
stopifnot(length(DJ) == 62L, all(is.finite(DJ)))

# Real GDP, FRED GDPC1 latest vintage (training file, through 2024 Q2) -- used only for REALIZED GDP inputs
GDPC1 <- read.csv("data_splits/training_macro/output_gap_indicators/GDPC1.csv")
gq <- quarter(GDPC1$observation_date)
gdp_level_log <- setNames(log(GDPC1$GDPC1), gq)
gdp_growth_pct <- setNames(100 * (gdp_level_log - c(NA, head(gdp_level_log, -1L))), gq)
gdp_real_level <- setNames(GDPC1$GDPC1, gq)
stopifnot(all(q %in% names(gdp_real_level)))

# Y-9C income-statement lines (training file, USD thousands) -- used for the NIR line split
LN <- read.csv("research_drivers_20261126/haiku_episode_angle/data_public/ms_lines_quarterly_2009Q1_2024Q2.csv")
stopifnot(identical(quarter(LN$date), q))
line_tot_nir <- LN$tot_nonint_income / 1e6
stopifnot(max(abs(line_tot_nir - bank$NIR)) < 1e-9, max(abs(LN$tot_int_income / 1e6 - bank$II)) < 1e-9)
lines_bn <- data.frame(A220 = LN$nir_trading / 1e6,
                       C888 = LN$nir_investment_banking / 1e6,
                       C886 = LN$nir_brokerage / 1e6)
lines_bn$Other <- line_tot_nir - rowSums(lines_bn)

# ---- frozen controls for origin o (ALFRED as-of, the frozen "As-of credit and labor" variant) -------
ctrl_cache <- new.env()
as_of_controls <- function(o) {
  key <- as.character(o)
  if (is.null(ctrl_cache[[key]])) ctrl_cache[[key]] <- quarterly_controls(o)
  ctrl_cache[[key]]
}

# ---- NIR engine with term-by-term decomposition -------------------------------------------------
# Same arithmetic as forecast_nir_from_gdp() in gdp_revenue_model.R. The frozen recursion is linear in the
# forcing, so each term's contribution to the forecast is computed separately:
#   increment_h = lag * increment_{h-1} + sum_k beta_k * X_{k,h},  increment_0 = dy_o
#   forecast_h  = (income_o + cumsum(increment)_h + mean8) / 2
#   => forecast_h - income_o = sum_k 0.5*cumsum(term_k)_h + 0.5*cumsum(momentum)_h + 0.5*(mean8 - income_o)
nir_engine <- function(income, equity_return, controls, firm_quarters, gdp, window = 32L,
                       future_gdp_growth = NULL, future_equity_return = rep(0, 9L), control_shifts = NULL) {
  o <- length(income)
  rows <- tail(seq_len(o), window)
  j <- match(firm_quarters[rows - 1L], gdp$Quarter)
  steps <- length(future_equity_return)
  paths <- gdp_driver(gdp[[2L]], j, future_gdp_growth, steps)
  paths[["2% gap change"]]$Historical[rows - 1L <= 4L] <- NA_real_
  dy <- diff1(income)
  hist <- cbind(Intercept = 1, Equity = equity_return[rows], Lag = lagged(dy, 1L)[rows],
                as.matrix(controls[rows - 1L, ]))
  projected <- as.matrix(as.data.frame(lapply(controls[seq_len(o - 1L), ], project, steps = steps)))
  if (!is.null(control_shifts)) projected <- projected + control_shifts
  future <- cbind(Intercept = 1, Equity = future_equity_return, projected)
  mean8 <- mean(tail(income, 8L))
  anchor_h <- rep(0.5 * (mean8 - income[o]), steps)
  forecasts <- list(); parts <- list(); betas <- list()
  for (nm in names(paths)) {
    gp <- paths[[nm]]
    x <- cbind(hist, GDP = gp$Historical)
    valid <- complete.cases(x)
    stopifnot(sum(valid) >= window - 3L)
    beta <- lm.fit(x[valid, ], dy[rows][valid])$coefficients
    stopifnot(all(is.finite(beta)), abs(beta[["Lag"]]) < .95)
    fx <- cbind(future, GDP = gp$Future)
    tn <- colnames(fx)
    lam <- unname(beta[["Lag"]])
    term_inc <- matrix(0, steps, length(tn), dimnames = list(NULL, tn))
    for (k in tn) {
      f <- fx[, k] * beta[[k]]
      last <- 0
      for (h in seq_len(steps)) { last <- lam * last + f[h]; term_inc[h, k] <- last }
    }
    mom_inc <- numeric(steps); last <- dy[o]
    for (h in seq_len(steps)) { last <- lam * last; mom_inc[h] <- last }
    total_inc <- rowSums(term_inc) + mom_inc
    fc <- (income[o] + cumsum(total_inc) + mean8) / 2
    part <- cbind(0.5 * apply(term_inc, 2L, cumsum), Momentum = 0.5 * cumsum(mom_inc), Anchor = anchor_h)
    stopifnot(max(abs(fc - (income[o] + rowSums(part)))) < 1e-9)
    forecasts[[nm]] <- fc; parts[[nm]] <- part; betas[[nm]] <- beta
  }
  avg <- (forecasts[[1L]] + forecasts[[2L]]) / 2
  avg_part <- (parts[[1L]] + parts[[2L]]) / 2
  list(forecast = avg, forecasts = forecasts, parts = avg_part, parts_by_spec = parts, betas = betas,
       gdp_forecast_spec = forecasts)
}

# ---- frozen-equivalent run for origin o with optional realized overrides ---------------------------
# ov fields (all optional; NULL = frozen assumption):
#   eq   : numeric(9) future equity returns (frozen: zeros)
#   gdp  : numeric(10) future GDP growth, % per quarter, for quarters o .. o+9 (frozen: projection)
#   ctrl : named list over Credit / Vacancies / Wages, each numeric(9) realized control values for
#          the NIR equation's future rows (row h = quarter o+h-1, the one-quarter lag used by the equation)
#   cpi  : numeric(9) CPI inflation, percent annual, quarters o+1 .. o+9 (frozen: AR projection)
run_origin <- function(o, ov = list(), target_dates = date[o + seq_len(9L)], window = 32L,
                       origin_controls = as_of_controls(o)) {
  steps <- length(target_dates)
  stopifnot(steps == 9L)
  known <- seq_len(o)
  targets <- quarter(target_dates)
  rows <- tail(seq_len(o), window)
  cre_index_change <- rep(0, steps)

  # Rate path and term path: frozen (SPF Philadelphia Fed path at origin; term held at origin)
  sp <- spf[spf$Origin == q[o], ]
  years <- as.integer(format(target_dates, "%Y")) - sp$Year
  years_after_quarterly <- years[seq_along(years) > 4L]
  extension <- if (length(years_after_quarterly)) paste0("TBILL", LETTERS[1L + years_after_quarterly]) else character()
  keys <- c(paste0("TBILL", 3:6), extension)
  rate <- pmax(0, as.numeric(sp[1L, keys]))
  term_path <- rep(term[o], steps)
  equity_path <- if (is.null(ov$eq)) rep(0, steps) else as.numeric(ov$eq)
  stopifnot(length(equity_path) == steps)

  # Gross and net interest: frozen (not replaced in any counterfactual)
  forward <- cbind(Short = rate, Term = term_path)
  past <- cbind(Short = short[known], Term = term[known])
  net <- bank$II - bank$IE
  gross_ii <- project_interest_ratio(400 * bank$II[known] / assets[known], past, forward, o, window = window) * assets[o] / 400
  gross_ie <- project_interest_ratio(400 * bank$IE[known] / liabilities[known], past, forward, o, window = window) * liabilities[o] / 400
  n <- net[o] + .25 * cumsum(project_margin_change(400 * net[known] / assets[known], short[known], term[known],
                                                    rate, term_path, window = window)) * assets[o] / 400
  mid <- (gross_ii + gross_ie) / 2
  ii <- mid + n / 2
  ie <- mid - n / 2

  # NIR
  vintage <- gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")]
  stopifnot(nrow(vintage) >= 120L, tail(vintage$Quarter, 1L) == q[o - 1L])
  stopifnot(identical(names(origin_controls), names(controls)), nrow(origin_controls) == o)
  shifts <- NULL
  if (length(ov$ctrl)) {
    proj <- as.matrix(as.data.frame(lapply(origin_controls[seq_len(o - 1L), ], project, steps = steps)))
    shifts <- matrix(0, steps, 3L, dimnames = list(NULL, names(controls)))
    for (cc in names(ov$ctrl)) {
      stopifnot(length(ov$ctrl[[cc]]) == steps)
      shifts[, cc] <- as.numeric(ov$ctrl[[cc]]) - proj[, cc]
    }
  }
  nir_fit <- nir_engine(bank$NIR[known], equity[known], origin_controls, q[known], vintage, window = window,
                        future_gdp_growth = ov$gdp, future_equity_return = equity_path,
                        control_shifts = shifts)
  nir <- nir_fit$forecast

  # NIE: compact AR path (75%) + cost bridge (25%), frozen structure
  delta <- diff1(bank$NIE[known])
  x <- cbind(1, lag1(delta)[rows], diff1(cre[known])[rows])
  beta <- lm.fit(x, delta[rows])$coefficients
  e <- tail(delta, 1L)
  compact <- bank$NIE[o] + cumsum(vapply(seq_len(steps), function(h) {
    e <<- beta[1L] + beta[2L] * e + beta[3L] * cre_index_change[h]
    e
  }, 0.0))
  pct <- comp[known] / (bank$NIR[known] + net[known])
  share <- vapply(targets, function(t) {
    recent <- tail(which(substr(q[known], 6L, 7L) == substr(t, 6L, 7L)), 4L)
    .7 * median(tail(pct, 12L)) + .3 * median(pct[recent])
  }, 0.0)
  xc <- tail(prices[known], 32L)
  center <- mean(xc)
  old <- head(xc, -1L) - center
  recent_c <- tail(xc, -1L) - center
  phi <- sum(old * recent_c) / max(sum(old^2), 1e-8)
  cpi_path <- pmax(0, pmin(8, center + min(.92, max(-.7, phi))^seq_len(steps) * (prices[o] - center))) / 100
  if (!is.null(ov$cpi)) cpi_path <- as.numeric(ov$cpi) / 100
  other <- mean(tail((bank$NIE - comp)[known], 4L))
  inflation_factor <- cumprod((1 + cpi_path)^.25)
  cost_forecast <- share * (nir + n) + other * inflation_factor
  nie <- .75 * compact + .25 * cost_forecast

  list(II = ii, IE = ie, NII = n, NIR = nir, NIE = nie,
       share = share, other = other, inflation_factor = inflation_factor, compact = compact,
       cost = cost_forecast, nir_parts = nir_fit$parts, nir_betas = nir_fit$betas,
       nir_forecasts_by_spec = nir_fit$forecasts)
}

# ---- actuals and realized-input paths for origin o (training quarters only) ------------------------
actuals <- function(o) {
  idx <- o + seq_len(9L)
  list(idx = idx, targets = quarter(date[idx]),
       NIR = bank$NIR[idx], NIE = bank$NIE[idx], II = bank$II[idx], IE = bank$IE[idx],
       NII = bank$II[idx] - bank$IE[idx], comp = comp[idx], assets = assets[idx], liab = liabilities[idx],
       NIR_lines = lapply(lines_bn, function(v) v[idx]), line_origin = sapply(lines_bn, function(v) v[o]))
}

realized_overrides <- function(o) {
  h <- seq_len(9L)
  g_src <- gdp_growth_pct[q[o + c(0:8)]]           # quarters o .. o+8, one-quarter lag convention
  list(
    Equity = list(eq = equity[o + h]),
    Credit = list(ctrl = list(Credit = controls$Credit[o + h - 1L])),
    Vacancies = list(ctrl = list(Vacancies = controls$Vacancies[o + h - 1L])),
    Wages = list(ctrl = list(Wages = controls$Wages[o + h - 1L])),
    GDP = list(gdp = c(as.numeric(g_src), as.numeric(g_src[9L]))),
    CPI = list(cpi = prices[o + h])
  )
}

# Merge override fragments for a subset of groups into one ov list
merge_ov <- function(frags) {
  ov <- list()
  for (f in frags) {
    if (!is.null(f$eq)) ov$eq <- f$eq
    if (!is.null(f$gdp)) ov$gdp <- f$gdp
    if (!is.null(f$cpi)) ov$cpi <- f$cpi
    if (!is.null(f$ctrl)) ov$ctrl <- c(ov$ctrl, f$ctrl)
  }
  ov
}

# Exact Shapley values over the six realized-input groups, for each output vector in `value_fun`.
SHAP_GROUPS <- c("Equity", "Credit", "Vacancies", "Wages", "GDP", "CPI")
shapley_values <- function(o, value_fun) {
  ovs <- realized_overrides(o)
  g <- SHAP_GROUPS
  n <- length(g)
  cache <- new.env()
  v_of <- function(S) {
    key <- if (length(S)) paste(sort(S), collapse = "|") else "<none>"
    if (!exists(key, envir = cache, inherits = FALSE)) {
      ov <- merge_ov(lapply(S, function(s) ovs[[s]]))
      assign(key, value_fun(run_origin(o, ov)), envir = cache)
    }
    get(key, envir = cache, inherits = FALSE)
  }
  phi <- lapply(seq_len(n), function(i) 0)
  names(phi) <- g
  others <- lapply(seq_len(n), function(i) setdiff(g, g[i]))
  for (i in seq_len(n)) {
    rest <- others[[i]]
    acc <- 0
    for (k in 0:(n - 1L)) {
      if (k == 0L) subsets <- list(character(0)) else subsets <- combn(rest, k, simplify = FALSE)
      w <- factorial(k) * factorial(n - k - 1L) / factorial(n)
      for (S in subsets) acc <- acc + w * (v_of(c(S, g[i])) - v_of(S))
    }
    phi[[i]] <- acc
  }
  list(phi = phi, v_empty = v_of(character(0)), v_full = v_of(g), n_runs = length(cache))
}

# ---- regime labels (see REGIMES.md) ----------------------------------------------------------------
rate_level <- function(d) ifelse(d > 0.50, "rising", ifelse(d < -0.50, "falling", "little change"))
equity_level <- function(r) ifelse(r > 0.10, "bull", ifelse(r < -0.05, "bear", "neutral"))
bs_level <- function(g) ifelse(g >= 0.10, "fast expansion", ifelse(g < 0, "contracting", "moderate"))
cyc_level <- function(g) ifelse(g >= 0.02, "above-trend", "below-trend")

regime_labels <- function(o) {
  idx <- o + 1:9
  vint <- gdp[gdp$Vintage == q[o], "Real_GDP"]
  trail_gdp_frac <- as.numeric(tail(vint, 1L) / tail(vint, 5L)[1L] - 1)   # four-quarter growth to q(o-1), vintage at origin
  data.frame(
    origin = q[o], origin_index = o,
    RATE_O = rate_level(short[o] - short[o - 4L]),
    EQ_O = equity_level(DJ[o] / DJ[o - 4L] - 1),
    BS_O = bs_level(assets[o] / assets[o - 4L] - 1),
    CYC_O = cyc_level(trail_gdp_frac),
    RATE_R = rate_level(mean(short[idx]) - short[o]),
    EQ_R = equity_level((DJ[o + 9L] / DJ[o])^(4 / 9) - 1),
    BS_R = bs_level((assets[o + 9L] / assets[o])^(4 / 9) - 1),
    CYC_R = cyc_level((gdp_real_level[q[o + 8L]] / gdp_real_level[q[o - 1L]])^(4 / 9) - 1),
    stringsAsFactors = FALSE
  )
}

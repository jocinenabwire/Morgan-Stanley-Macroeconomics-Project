# 05_ext_engine.R -- window-parameterised replay engine for the extended regime sample.
#
# DIAGNOSTIC REPLAY WITH A MODIFIED ESTIMATION WINDOW. At win = 32 it is the frozen specification (checked in
# 06_reproduce_ext.R); at win = 20 it is the modified replay pre-registered in PREREGISTRATION.md section 1.
#
# What is taken from the frozen tree, unchanged:
#   research_training_20261122/followup/origin_model.R   (data layer: training rows, spectra, frozen NIR/NII helpers;
#                                                         sources gdp_revenue_model.R and net_interest_model.R)
#   net_ridge(), project_interest_ratio(), project_margin_change()   (net_interest_model.R; only the window arg is used)
# What is replaced here (logic copied line by line from the frozen code, with the window as an argument):
#   project()        -> project_w()     (AR(2) fit window: tail(x, 32) -> tail(x, win))
#   gdp_driver()     -> gdp_driver_w()  (calls project_w)
#   nir_engine()     -> nir_engine_w()  (regression rows and projection window = win)
#   run_origin()     -> run_origin_w()  (NIE regression rows, CPI centre window and ridge windows = win;
#                                        the vintage-length guard becomes "starts 1985 Q1, ends q(o-1)")
#   as_of_controls() -> ext_controls()  (extended ALFRED vintages; wages flagged where unavailable)
# Real-time inputs (extended, all as-of):
#   gdp     : 2014 Q2 - 2017 Q1 vintages (new) + frozen 2017 Q2 - 2022 Q1 + 2024 Q2
#   spf     : spf_treasury_median_extended.csv (new + frozen 20 + 2024 Q2)
#   vintages: alfred_controls_vintages (frozen) + alfred_controls_vintages_2014Q2_2017Q1 (new)
#
# Run from the repository root. Scripts that source this file set nothing else.

stopifnot(file.exists("research_training_20261122/followup/origin_model.R"))
E <- "research_regimes_20261126/extended_regimes"

suppressWarnings(source("research_training_20261122/followup/origin_model.R"))   # frozen data layer, unchanged
# note: origin_model.R has already stopped on any inconsistency in the frozen (archived) inputs.

# ---- extended real-time inputs ----------------------------------------------------------------------------
gdp_new <- read.csv(file.path(E, "inputs/philadelphia_real_gdp_vintages_2014Q2_2017Q1.csv"))
gdp <- rbind(gdp_new, read.csv("research_training_20261122/followup/philadelphia_real_gdp_vintages.csv"),
             read.csv("research_training_20261122/followup/philadelphia_real_gdp_2024Q2.csv"))
stopifnot(all(gdp$Quarter < gdp$Vintage), !anyDuplicated(gdp[c("Vintage", "Quarter")]))

spf <- read.csv(file.path(E, "inputs/spf_treasury_median_extended.csv"))
stopifnot(all(as.Date(spf$Released) <= date[match(spf$Origin, q)]))

vintages <- rbind(read.csv("research_training_20261122/followup/alfred_controls_vintages.csv"),
                  read.csv(file.path(E, "inputs/alfred_controls_vintages_2014Q2_2017Q1.csv")))
vintages$Vintage_date <- as.character(vintages$Vintage_date)
stopifnot(all(vintages$Observation_date < vintages$Vintage_date), !anyDuplicated(vintages[1:3]))
# ALFRED vintage dates for which the wages series is NOT on ALFRED (HTTP 404, see alfred_as_of_availability.csv)
ALFRED_UNAVAILABLE <- read.csv(file.path(E, "inputs/alfred_as_of_availability.csv"))
ALFRED_UNAVAILABLE <- ALFRED_UNAVAILABLE[ALFRED_UNAVAILABLE$Status != "ok", c("Series", "Vintage_date")]

# ---- training-only objects that common.R defines (identical code, training rows through 2024 Q2) ----------------
DJ <- m[["Dow Jones Total Stock Market Index (Level)"]]
stopifnot(length(DJ) == 62L, all(is.finite(DJ)))
GDPC1 <- read.csv("data_splits/training_macro/output_gap_indicators/GDPC1.csv")
gq <- quarter(GDPC1$observation_date)
gdp_level_log <- setNames(log(GDPC1$GDPC1), gq)
gdp_growth_pct <- setNames(100 * (gdp_level_log - c(NA, head(gdp_level_log, -1L))), gq)
gdp_real_level <- setNames(GDPC1$GDPC1, gq)
stopifnot(all(q %in% names(gdp_real_level)))
LN <- read.csv("research_drivers_20261126/haiku_episode_angle/data_public/ms_lines_quarterly_2009Q1_2024Q2.csv")
stopifnot(identical(quarter(LN$date), q))
line_tot_nir <- LN$tot_nonint_income / 1e6
stopifnot(max(abs(line_tot_nir - bank$NIR)) < 1e-9, max(abs(LN$tot_int_income / 1e6 - bank$II)) < 1e-9)
lines_bn <- data.frame(A220 = LN$nir_trading / 1e6, C888 = LN$nir_investment_banking / 1e6,
                       C886 = LN$nir_brokerage / 1e6)
lines_bn$Other <- line_tot_nir - rowSums(lines_bn)

# ---- ALFRED as-of controls, extended; wages flagged where the vintage is missing ----------------------------
ctrl_cache <- new.env()
ext_controls <- function(o) {
  key <- as.character(o)
  if (!is.null(ctrl_cache[[key]])) return(ctrl_cache[[key]])
  vdate <- format(date[o], "%Y-%m-%d")
  rows <- vintages[vintages$Vintage_date == vdate, ]
  compute <- function(id) {
    z <- rows[rows$Series == id, ]
    dates <- quarter(z$Observation_date)
    enough <- table(dates)[intersect(q[seq_len(o - 1L)], dates)]
    size <- c(NFCICREDIT = 12L, JTSJOL = 3L, UNEMPLOY = 3L, CIU202520A000000I = 1L)
    stopifnot(all(enough >= size[[id]]))
    ans <- tapply(z$Value, dates, mean)
    stopifnot(length(ans) > 30L)
    ans
  }
  credit <- compute("NFCICREDIT")
  vacancies <- compute("JTSJOL")
  unemployed <- compute("UNEMPLOY")
  ratio <- log(vacancies / unemployed[names(vacancies)])
  g <- q[seq_len(o)]
  wage_flag <- any(ALFRED_UNAVAILABLE$Series == "CIU202520A000000I" & ALFRED_UNAVAILABLE$Vintage_date == vdate)
  if (wage_flag) {
    # FLAG: no as-of wages vintage at this origin; the latest-vintage wage control is used (task rule).
    wage_growth <- controls$Wages[seq_len(o)]
  } else {
    wages <- compute("CIU202520A000000I")
    wage_growth <- 100 * (wages / lagged(wages, 4L) - 1)
    wage_growth <- unname(wage_growth[g])
  }
  ans <- data.frame(Credit = unname(credit[g]), Vacancies = unname(ratio[g]), Wages = unname(wage_growth))
  if (!all(is.finite(as.matrix(head(ans, -1L))))) {
    incomplete <- g[head(!complete.cases(ans), -1L)]
    stop("Incomplete as-of data for ", q[o], ": ", paste(incomplete, collapse = ", "))
  }
  attr(ans, "wage_flagged") <- wage_flag
  ctrl_cache[[key]] <- ans
  ans
}

# ---- windowed AR(2) projection (frozen project(), with the fit window = win) -----------------------------------
project_w <- function(x, steps = horizon, p = 2L, win) {
  observed <- tail(x, win)
  center <- mean(observed)
  z <- embed(observed - center, p + 1L)
  fit <- lm.fit(z[, -1L, drop = FALSE], z[, 1L])
  phi <- fit$coefficients
  if (fit$rank != p || any(!is.finite(phi))) return(rep(tail(observed, 1L), steps))
  if (p == 2L && any(Mod(polyroot(c(1, -phi))) <= 1 / .97)) return(project_w(x, steps, 1L, win))
  if (p == 1L) phi <- max(-.93, min(.93, phi))
  state <- rev(tail(observed - center, p))
  center + vapply(seq_len(steps), function(i) {
    next_value <- sum(phi * state)
    state <<- head(c(next_value, state), p)
    next_value
  }, 0.0)
}

# ---- GDP driver (frozen gdp_driver(), calling project_w) ------------------------------------------------
gdp_driver_w <- function(x, j, future_gdp_growth = NULL, steps = horizon, win) {
  g <- log(x)
  idx <- seq_along(g)
  slope <- log(1.02) / 4
  anchor <- lagged(as.numeric(stats::filter(g - slope * idx, rep(.025, 40L), sides = 1L)), 1L)
  trend_gap <- 100 * expm1(g - (anchor + slope * idx))
  trend_path <- year_change(c(trend_gap, project_w(trend_gap, steps = steps, win = win)))
  ham_x <- ham_matrix(100 * g)
  ham_fit <- function(i) {
    r <- seq.int(12L, i)
    coef <- lm.fit(ham_x[r, ], (100 * g)[r])$coefficients
    stopifnot(all(is.finite(coef)))
    coef
  }
  ham <- vapply(j, function(i) 100 * g[i] - sum(ham_x[i, ] * ham_fit(i - 1L)), 0.0)
  projected_growth <- project_w(diff1(100 * g), steps + 1L, win = win)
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
  ham_f <- (all_log - drop(ham_matrix(all_log) %*% ham_fit(length(g))))[length(g) + seq_len(steps)]
  list("2% gap change" = list(Historical = year_change(trend_gap)[j], Future = tail(trend_path, steps),
                             Latest = tail(year_change(trend_gap), 1L)),
       Hamilton = list(Historical = ham, Future = ham_f, Latest = tail(ham, 1L)))
}

# ---- NIR engine with term-by-term decomposition (frozen nir_engine(), window = win) --------------------------
nir_engine_w <- function(income, equity_return, controls_o, firm_quarters, gdp_v, win,
                         future_gdp_growth = NULL, future_equity_return = rep(0, 9L), control_shifts = NULL) {
  o <- length(income)
  rows <- tail(seq_len(o), win)
  j <- match(firm_quarters[rows - 1L], gdp_v$Quarter)
  steps <- length(future_equity_return)
  paths <- gdp_driver_w(gdp_v[[2L]], j, future_gdp_growth, steps, win)
  paths[["2% gap change"]]$Historical[rows - 1L <= 4L] <- NA_real_
  dy <- diff1(income)
  hist <- cbind(Intercept = 1, Equity = equity_return[rows], Lag = lagged(dy, 1L)[rows],
                as.matrix(controls_o[rows - 1L, ]))
  projected <- as.matrix(as.data.frame(lapply(controls_o[seq_len(o - 1L), ], project_w, steps = steps, win = win)))
  if (!is.null(control_shifts)) projected <- projected + control_shifts
  future <- cbind(Intercept = 1, Equity = future_equity_return, projected)
  mean8 <- mean(tail(income, 8L))
  anchor_h <- rep(0.5 * (mean8 - income[o]), steps)
  forecasts <- list(); parts <- list(); betas <- list()
  for (nm in names(paths)) {
    gp <- paths[[nm]]
    x <- cbind(hist, GDP = gp$Historical)
    valid <- complete.cases(x)
    stopifnot(sum(valid) >= win - 3L)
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
  list(forecast = avg, forecasts = forecasts, parts = avg_part, parts_by_spec = parts, betas = betas)
}

# ---- frozen-equivalent run for origin o with optional realized overrides, window = win ------------------------
run_origin_w <- function(o, ov = list(), win, origin_controls = ext_controls(o)) {
  steps <- 9L
  target_dates <- date[o + seq_len(steps)]
  known <- seq_len(o)
  targets <- quarter(target_dates)
  rows <- tail(seq_len(o), win)

  sp <- spf[spf$Origin == q[o], ]
  stopifnot(nrow(sp) == 1L)
  years <- as.integer(format(target_dates, "%Y")) - sp$Year
  years_after_quarterly <- years[seq_along(years) > 4L]
  extension <- if (length(years_after_quarterly)) paste0("TBILL", LETTERS[1L + years_after_quarterly]) else character()
  keys <- c(paste0("TBILL", 3:6), extension)
  rate <- pmax(0, as.numeric(sp[1L, keys]))
  term_path <- rep(term[o], steps)
  equity_path <- if (is.null(ov$eq)) rep(0, steps) else as.numeric(ov$eq)
  stopifnot(length(equity_path) == steps)

  forward <- cbind(Short = rate, Term = term_path)
  past <- cbind(Short = short[known], Term = term[known])
  net <- bank$II - bank$IE
  gross_ii <- project_interest_ratio(400 * bank$II[known] / assets[known], past, forward, o, window = win) * assets[o] / 400
  gross_ie <- project_interest_ratio(400 * bank$IE[known] / liabilities[known], past, forward, o, window = win) * liabilities[o] / 400
  n <- net[o] + .25 * cumsum(project_margin_change(400 * net[known] / assets[known], short[known], term[known],
                                                    rate, term_path, window = win)) * assets[o] / 400
  mid <- (gross_ii + gross_ie) / 2
  ii <- mid + n / 2
  ie <- mid - n / 2

  vintage <- gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")]
  # replaces the frozen 'nrow >= 120' guard: the vintage must start at 1985 Q1 and end at q(o-1)
  stopifnot(vintage$Quarter[1L] == "1985 Q1", tail(vintage$Quarter, 1L) == q[o - 1L])
  stopifnot(identical(names(origin_controls)[1:3], names(controls)), nrow(origin_controls) == o)
  shifts <- NULL
  if (length(ov$ctrl)) {
    proj <- as.matrix(as.data.frame(lapply(origin_controls[seq_len(o - 1L), ], project_w, steps = steps, win = win)))
    shifts <- matrix(0, steps, 3L, dimnames = list(NULL, names(controls)))
    for (cc in names(ov$ctrl)) {
      stopifnot(length(ov$ctrl[[cc]]) == steps)
      shifts[, cc] <- as.numeric(ov$ctrl[[cc]]) - proj[, cc]
    }
  }
  nir_fit <- nir_engine_w(bank$NIR[known], equity[known], origin_controls, q[known], vintage, win,
                          future_gdp_growth = ov$gdp, future_equity_return = equity_path, control_shifts = shifts)
  nir <- nir_fit$forecast

  # NIE: compact AR path (75%) + cost bridge (25%); regression rows = win
  delta <- diff1(bank$NIE[known])
  x <- cbind(1, lag1(delta)[rows], diff1(cre[known])[rows])
  beta <- lm.fit(x, delta[rows])$coefficients
  e <- tail(delta, 1L)
  cre_index_change <- rep(0, steps)
  compact <- bank$NIE[o] + cumsum(vapply(seq_len(steps), function(h) {
    e <<- beta[1L] + beta[2L] * e + beta[3L] * cre_index_change[h]
    e
  }, 0.0))
  pct <- comp[known] / (bank$NIR[known] + net[known])
  share <- vapply(targets, function(t) {
    recent <- tail(which(substr(q[known], 6L, 7L) == substr(t, 6L, 7L)), 4L)
    .7 * median(tail(pct, 12L)) + .3 * median(pct[recent])
  }, 0.0)
  xc <- tail(prices[known], win)                       # CPI centre window = win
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

# ---- actuals and realized-input paths (training quarters only) ----------------------------------------------
actuals <- function(o) {
  idx <- o + seq_len(9L)
  list(idx = idx, targets = quarter(date[idx]),
       NIR = bank$NIR[idx], NIE = bank$NIE[idx], II = bank$II[idx], IE = bank$IE[idx],
       NII = bank$II[idx] - bank$IE[idx], comp = comp[idx], assets = assets[idx], liab = liabilities[idx],
       NIR_lines = lapply(lines_bn, function(v) v[idx]), line_origin = sapply(lines_bn, function(v) v[o]))
}

realized_overrides <- function(o) {
  h <- seq_len(9L)
  g_src <- gdp_growth_pct[q[o + c(0:8)]]
  list(
    Equity = list(eq = equity[o + h]),
    Credit = list(ctrl = list(Credit = controls$Credit[o + h - 1L])),
    Vacancies = list(ctrl = list(Vacancies = controls$Vacancies[o + h - 1L])),
    Wages = list(ctrl = list(Wages = controls$Wages[o + h - 1L])),
    GDP = list(gdp = c(as.numeric(g_src), as.numeric(g_src[9L]))),
    CPI = list(cpi = prices[o + h])
  )
}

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

SHAP_GROUPS <- c("Equity", "Credit", "Vacancies", "Wages", "GDP", "CPI")
shapley_values_w <- function(o, value_fun, win) {
  ovs <- realized_overrides(o)
  g <- SHAP_GROUPS
  n <- length(g)
  cache <- new.env()
  v_of <- function(S) {
    key <- if (length(S)) paste(sort(S), collapse = "|") else "<none>"
    if (!exists(key, envir = cache, inherits = FALSE)) {
      ov <- merge_ov(lapply(S, function(s) ovs[[s]]))
      assign(key, value_fun(run_origin_w(o, ov, win)), envir = cache)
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
      subsets <- if (k == 0L) list(character(0)) else combn(rest, k, simplify = FALSE)
      w <- factorial(k) * factorial(n - k - 1L) / factorial(n)
      for (S in subsets) acc <- acc + w * (v_of(c(S, g[i])) - v_of(S))
    }
    phi[[i]] <- acc
  }
  list(phi = phi, v_empty = v_of(character(0)), v_full = v_of(g), n_runs = length(cache))
}

# ---- regime labels (REGIMES.md section 1, plus the new labels from PREREGISTRATION.md section 3) ----------------
rate_level <- function(d) ifelse(d > 0.50, "rising", ifelse(d < -0.50, "falling", "little change"))
equity_level <- function(r) ifelse(r > 0.10, "bull", ifelse(r < -0.05, "bear", "neutral"))
bs_level <- function(g) ifelse(g >= 0.10, "fast expansion", ifelse(g < 0, "contracting", "moderate"))
cyc_level <- function(g) ifelse(g >= 0.02, "above-trend", "below-trend")

regime_labels_w <- function(o) {
  idx <- o + 1:9
  vint <- gdp[gdp$Vintage == q[o], "Real_GDP"]
  trail_gdp_frac <- as.numeric(tail(vint, 1L) / tail(vint, 5L)[1L] - 1)
  qy <- as.integer(substr(q[o], 1, 4)) * 4L + as.integer(substr(q[o], 7, 7))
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
    ZERO_O = short[o] < 0.5,
    ZERO_R = mean(short[idx]) < 0.5,
    HIKE_CAL = qy >= 2015L * 4L + 4L & qy <= 2018L * 4L + 4L,
    origin_short = short[o],
    stringsAsFactors = FALSE
  )
}

# ---- one origin's full decomposition (same tests as 02_decompose.R, window = win) -------------------------------
decompose_origin_w <- function(o, win) {
  long <- list()
  add <- function(comp, piece, basis, value, meaning, share = NA_real_, share_def = "") {
    long[[length(long) + 1L]] <<- data.frame(origin = q[o], origin_index = o, component = comp, piece = piece,
                                             basis = basis, value_bn = value, value_meaning = meaning,
                                             share = share, share_definition = share_def, stringsAsFactors = FALSE)
  }
  FC_NOTE <- "forecast change, realized-input minus frozen (bn, 9q sum)"
  ER_NOTE <- "contribution to forecast-minus-actual error (bn, 9q sum)"
  SH_NIR  <- "value / (actual - forecast) for NIR"
  SH_ERR  <- "value / (forecast - actual) for the same component"

  base <- run_origin_w(o, list(), win)
  act <- actuals(o)
  rows <- tail(seq_len(o), win)

  F_nir <- sum(base$NIR); A_nir <- sum(act$NIR); e_nir <- F_nir - A_nir; miss_nir <- A_nir - F_nir
  add("NIR", "error_total", "frozen", e_nir, ER_NOTE, 1, SH_ERR)

  r_o <- mean(bank$NIR[rows] / assets[rows])
  S_real <- r_o * sum(act$assets - assets[o])
  add("NIR", "scale_realized_assets_origin_ratio", "realized-scale (origin-window ratio)", S_real, FC_NOTE, S_real / miss_nir, SH_NIR)
  g4 <- assets[o] / assets[o - 4L] - 1
  A_trend <- assets[o] * (1 + g4)^(seq_len(9L) / 4)
  S_trend <- r_o * sum(A_trend - assets[o])
  add("NIR", "scale_trailing_growth_assets_origin_ratio", "origin-observable", S_trend, FC_NOTE, S_trend / miss_nir, SH_NIR)

  line_growth <- sapply(names(act$NIR_lines), function(L) sum(act$NIR_lines[[L]] - act$line_origin[[L]]))
  for (L in names(line_growth)) {
    add("NIR", paste0("line_", L, "_actual_growth_vs_flat"), "realized (line split)", line_growth[[L]],
        "realized growth vs flat origin base (bn, 9q sum)", line_growth[[L]] / miss_nir, SH_NIR)
  }
  top_line <- names(line_growth)[which.max(abs(line_growth))]

  value_fun <- function(out) c(NIR = sum(out$NIR), NIE = sum(out$NIE), II = sum(out$II), IE = sum(out$IE))
  sh <- shapley_values_w(o, value_fun, win)
  for (g in names(sh$phi)) {
    add("NIR", paste0("shapley_", g), "realized (structure vs inputs)", sh$phi[[g]][["NIR"]], FC_NOTE,
        sh$phi[[g]][["NIR"]] / miss_nir, SH_NIR)
  }
  for (out_name in c("NIR", "NIE", "II", "IE")) {
    stopifnot(abs(sum(sapply(sh$phi, function(v) v[[out_name]])) - (sh$v_full[[out_name]] - sh$v_empty[[out_name]])) < 1e-9)
  }
  shap_all_nir <- sh$v_full[["NIR"]] - sh$v_empty[["NIR"]]
  add("NIR", "shapley_all_six_realized", "realized (structure vs inputs)", shap_all_nir, FC_NOTE, shap_all_nir / miss_nir, SH_NIR)
  closure_inputs <- shap_all_nir / miss_nir
  closure_equity <- sh$phi[["Equity"]][["NIR"]] / miss_nir

  bet <- base$nir_betas
  beta_eq <- c(bet[["2% gap change"]][["Equity"]], bet[["Hamilton"]][["Equity"]])
  beta_cr <- c(bet[["2% gap change"]][["Credit"]], bet[["Hamilton"]][["Credit"]])
  beta_vac <- c(bet[["2% gap change"]][["Vacancies"]], bet[["Hamilton"]][["Vacancies"]])
  beta_wag <- c(bet[["2% gap change"]][["Wages"]], bet[["Hamilton"]][["Wages"]])
  beta_lag <- c(bet[["2% gap change"]][["Lag"]], bet[["Hamilton"]][["Lag"]])

  eq_trail <- rep(mean(equity[(o - 3L):o]), 9L)
  trail_out <- run_origin_w(o, list(eq = eq_trail), win)
  d_trail <- sum(trail_out$NIR) - F_nir
  add("NIR", "equity_trailing_mean_path_origin_observable", "origin-observable", d_trail, FC_NOTE, d_trail / miss_nir, SH_NIR)
  closure_trail_eq <- d_trail / miss_nir

  parts <- base$nir_parts
  psum <- colSums(parts)
  for (k in names(psum)) {
    add("NIR", paste0("parts_", k), "frozen structure (accounting)", psum[[k]],
        "contribution to frozen forecast change from origin (bn, 9q sum)", psum[[k]] / miss_nir, SH_NIR)
  }
  g_term <- psum[["GDP"]]; a_term <- psum[["Anchor"]]
  harm_gdp <- abs(e_nir - g_term) < abs(e_nir)
  harm_anchor <- abs(e_nir - a_term) < abs(e_nir)
  beta_2 <- base$nir_betas[["2% gap change"]][["GDP"]]
  beta_h <- base$nir_betas[["Hamilton"]][["GDP"]]

  # ---- NIE ----
  R_F <- base$NIR + base$NII
  R_A <- act$NIR + act$NII
  e_nie <- sum(base$NIE) - sum(act$NIE)
  ar_unw <- sum(base$compact - act$NIE)
  ar_w <- .75 * ar_unw
  share <- base$share
  pass <- .25 * sum(share * (R_F - R_A))
  ratio_piece <- .25 * sum(share * R_A - act$comp)
  noncomp <- .25 * sum(base$other * base$inflation_factor - (act$NIE - act$comp))
  stopifnot(abs(ar_w + pass + ratio_piece + noncomp - e_nie) < 1e-9)
  full_bridge_real_rev <- sum(share * R_A - act$comp) + sum(base$other * base$inflation_factor - (act$NIE - act$comp))
  comp_ratio_real <- sum(act$comp) / sum(R_A)
  model_share <- mean(share)
  # T8c (exploratory, TRAINING_DIAGNOSIS section 8): bridge-only NIE with frozen revenue (weight 1 on the bridge)
  bridge_only_nie <- sum(base$cost)                                    # bridge cost forecast, frozen revenue
  e_bridge_only <- bridge_only_nie - sum(act$NIE)
  add("NIE", "error_total", "frozen", e_nie, ER_NOTE, 1, SH_ERR)
  add("NIE", "ar_compact_path_x0.75", "frozen structure", ar_w, ER_NOTE, ar_w / e_nie, SH_ERR)
  add("NIE", "bridge_revenue_passthrough_x0.25", "frozen structure", pass, ER_NOTE, pass / e_nie, SH_ERR)
  add("NIE", "bridge_compensation_ratio_x0.25", "frozen structure", ratio_piece, ER_NOTE, ratio_piece / e_nie, SH_ERR)
  add("NIE", "bridge_noncompensation_x0.25", "frozen structure", noncomp, ER_NOTE, noncomp / e_nie, SH_ERR)
  add("NIE", "ar_compact_path_unweighted", "frozen structure", ar_unw, ER_NOTE, NA_real_, "")
  add("NIE", "bridge_fullweight_realized_revenue", "realized revenue (diagnostic)", full_bridge_real_rev, ER_NOTE, NA_real_, "")
  add("NIE", "compensation_share_real_over_window", "realized", comp_ratio_real, "comp / (NIR+NII), window ratio", NA_real_, "")
  add("NIE", "compensation_share_model_mean", "frozen", model_share, "model share (mean over window)", NA_real_, "")

  # ---- NII / gross ----
  e_ii <- sum(base$II - act$II); e_ie <- sum(base$IE - act$IE); e_nii <- e_ii - e_ie
  S_ii <- sum(base$II * (act$assets / assets[o] - 1))
  S_ie <- sum(base$IE * (act$liab / liabilities[o] - 1))
  e_ppnr <- e_nir + e_nii - e_nie

  # rows that complete the long table (same keys and meanings as 02_decompose.R)
  add("NIR", "frozen_growth_vs_flat", "frozen", F_nir - 9 * bank$NIR[o], "frozen forecast growth vs flat (bn)",
      (F_nir - 9 * bank$NIR[o]) / miss_nir, SH_NIR)
  add("NIR", "gdp_coefficient_2pct_spec", "origin-observable", beta_2, "fitted GDP coefficient (NIR change per pp GDP driver)")
  add("NIR", "gdp_coefficient_hamilton_spec", "origin-observable", beta_h, "fitted GDP coefficient (NIR change per pp GDP driver)")
  for (g in names(sh$phi)) {
    add("NIE", paste0("shapley_", g), "realized (structure vs inputs)", sh$phi[[g]][["NIE"]], FC_NOTE,
        sh$phi[[g]][["NIE"]] / (-e_nie), "value / (actual - forecast) for NIE")
  }
  add("NIE", "shapley_all_six_realized", "realized (structure vs inputs)", sh$v_full[["NIE"]] - sh$v_empty[["NIE"]],
      FC_NOTE, (sh$v_full[["NIE"]] - sh$v_empty[["NIE"]]) / (-e_nie), "value / (actual - forecast) for NIE")
  add("II", "error_total", "frozen", e_ii, ER_NOTE, NA_real_, "")
  add("II", "scale_realized_assets_on_frozen_II", "realized-scale", S_ii, FC_NOTE, S_ii / (-e_ii), "value / (actual - forecast) for II")
  add("IE", "error_total", "frozen", e_ie, ER_NOTE, NA_real_, "")
  add("IE", "scale_realized_liabilities_on_frozen_IE", "realized-scale", S_ie, FC_NOTE, S_ie / (-e_ie), "value / (actual - forecast) for IE")
  add("NII", "error_total_net", "frozen", e_nii, ER_NOTE, NA_real_, "")
  add("NII", "scale_net_on_frozen_NII", "realized-scale", S_ii - S_ie, FC_NOTE, NA_real_, "")
  add("PPNR", "error_total", "frozen", e_ppnr, ER_NOTE, NA_real_, "")
  add("PPNR", "from_NIR", "frozen", e_nir, ER_NOTE, e_nir / e_ppnr, "share of PPNR error")
  add("PPNR", "from_NII", "frozen", e_nii, ER_NOTE, e_nii / e_ppnr, "share of PPNR error")
  add("PPNR", "from_NIE_negative", "frozen", -e_nie, ER_NOTE, -e_nie / e_ppnr, "share of PPNR error")

  wide <- data.frame(
    origin = q[o], origin_index = o,
    err_NIR = e_nir, err_NIE = e_nie, err_II = e_ii, err_IE = e_ie, err_NII = e_nii, err_PPNR = e_ppnr,
    miss_NIR = miss_nir,
    T1_scale_realized = S_real, T1_closure = S_real / miss_nir, T1_hold = S_real / miss_nir >= 0.25,
    T1b_scale_trailing = S_trend, T1b_closure = S_trend / miss_nir, T1b_hold = S_trend / miss_nir >= 0.25,
    T2_top_line = top_line, T2_top_line_growth = line_growth[[top_line]],
    T2_growth_A220 = line_growth[["A220"]], T2_growth_C888 = line_growth[["C888"]],
    T2_growth_C886 = line_growth[["C886"]], T2_growth_Other = line_growth[["Other"]],
    T3_shapley_inputs = shap_all_nir, T3_closure = closure_inputs, T3_hold_structure = abs(closure_inputs) < 0.5,
    T4_shapley_equity = sh$phi[["Equity"]][["NIR"]], T4_closure = closure_equity, T4_hold = closure_equity >= 0.10,
    T4b_trailing_equity_change = d_trail, T4b_closure = closure_trail_eq, T4b_hold = closure_trail_eq >= 0.10,
    beta_equity_2pct = beta_eq[1], beta_equity_hamilton = beta_eq[2], beta_credit_2pct = beta_cr[1],
    beta_vacancies_2pct = beta_vac[1], beta_wages_2pct = beta_wag[1], beta_lag_2pct = beta_lag[1],
    beta_lag_hamilton = beta_lag[2],
    T5_gdp_term = g_term, T5_harmful = harm_gdp, T5b_gdp_coef_2pct = beta_2, T5b_gdp_coef_hamilton = beta_h,
    T5b_hold_both_negative = beta_2 < 0 & beta_h < 0,
    T6_anchor_term = a_term, T6_harmful = harm_anchor,
    T7_ar_share_of_NIE_error = ar_w / e_nie, T7_hold = ar_w / e_nie >= 0.5,
    T8_comp_share_real = comp_ratio_real, T8_comp_share_model = model_share,
    T8a_hold_ratio = abs(comp_ratio_real - model_share) <= 0.05,
    T8_bridge_realrev_error = full_bridge_real_rev, T8_ar_unweighted_error = ar_unw,
    T8b_hold_bridge_beats_ar = abs(full_bridge_real_rev) < abs(ar_unw),
    T8_hold = abs(comp_ratio_real - model_share) <= 0.05 & abs(full_bridge_real_rev) < abs(ar_unw),
    T8c_bridge_only_error = e_bridge_only, T8c_hold_bridge_only_better = abs(e_bridge_only) < abs(e_nie),
    T9_hold_net_small = abs(e_nii) < 0.25 * max(abs(e_ii), abs(e_ie)),
    T10_gross_closure_II = S_ii / (-e_ii), T10_gross_closure_IE = S_ie / (-e_ie),
    shapley_Credit_NIR = sh$phi[["Credit"]][["NIR"]], shapley_Vacancies_NIR = sh$phi[["Vacancies"]][["NIR"]],
    shapley_Wages_NIR = sh$phi[["Wages"]][["NIR"]], shapley_GDP_NIR = sh$phi[["GDP"]][["NIR"]],
    shapley_CPI_NIE = sh$phi[["CPI"]][["NIE"]], shapley_all_NIE = sh$v_full[["NIE"]] - sh$v_empty[["NIE"]],
    wage_flagged = attr(ext_controls(o), "wage_flagged"),
    stringsAsFactors = FALSE)
  list(wide = wide, long = do.call(rbind, long),
       paths = data.frame(origin = q[o], origin_index = o, NIR_forecast_sum = F_nir, NIR_actual_sum = A_nir,
                          NIE_forecast_sum = sum(base$NIE), NIE_actual_sum = sum(act$NIE),
                          II_forecast_sum = sum(base$II), II_actual_sum = sum(act$II),
                          IE_forecast_sum = sum(base$IE), IE_actual_sum = sum(act$IE)))
}

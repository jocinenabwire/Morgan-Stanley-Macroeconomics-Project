# Run from the project root: Rscript --vanilla research_training_20261122/run_cycle_and_repricing.R
# The firm and historical macro reads stop at the approved training cutoff.
main <- function() {
  root <- normalizePath(".")
  out <- file.path(root, "research_training_20261122")
  source("OLS_origin_predictors.R", local = TRUE)
  window <- 32L
  horizon <- 9L
  fit_count <- 0L

  quarter <- function(x) {
    x <- as.Date(x)
    paste(format(x, "%Y"), paste0("Q", (as.integer(format(x, "%m")) - 1L) %/% 3L + 1L))
  }
  lagged <- function(x, lag = 1L) c(rep(NA_real_, lag), head(x, -lag))
  difference <- function(x) x - lagged(x)
  growth <- function(x) difference(100 * log(x))
  fit <- function(x, y, penalty = 0) {
    x <- as.matrix(x)
    if (!is.numeric(x) || any(!is.finite(x)) || any(!is.finite(y))) {
      stop("Non-finite fit input: ", paste(colnames(x), collapse = ", "))
    }
    fit_count <<- fit_count + 1L
    if (penalty == 0) {
      obj <- lm.fit(x, y)
      stopifnot(obj$rank == ncol(x))
      return(setNames(obj$coefficients, colnames(x)))
    }
    # Scale the penalty to each regressor's within-window variance.
    scale <- colSums(sweep(x, 2L, colMeans(x)) ^ 2)
    coefficients <- solve(crossprod(x) + diag(penalty * pmax(scale, 1e-7)), crossprod(x, y))
    setNames(drop(coefficients), colnames(x))
  }
  ar_path <- function(x, steps, p = 1L) {
    x <- tail(x, window)
    if (sd(x) < 1e-8) return(rep(tail(x, 1L), steps))
    center <- mean(x)
    z <- embed(x - center, p + 1L)
    fit <- fit(z[, -1L, drop = FALSE], z[, 1L])
    if (p == 2L && any(Mod(polyroot(c(1, -fit))) <= 1 / .97)) return(ar_path(x, steps, 1L))
    if (p == 1L) fit <- max(-.93, min(.93, fit))
    state <- rev(tail(x - center, p))
    path <- numeric(steps)
    for (h in seq_len(steps)) {
      path[h] <- sum(fit * state)
      state <- head(c(path[h], state), p)
    }
    center + path
  }

  train <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv", check.names = FALSE)
  q <- quarter(train$Date)
  stopifnot(length(q) == 62L, tail(q, 1L) == "2024 Q2")
  cols <- c("Total interest income", "Total interest expense",
            "Total noninterest income", "Total noninterest expense")
  y <- setNames(train[cols] / 1e6, c("II", "IE", "NIR", "NIE"))
  sources <- read_ppnr_origin_sources(q)
  macro <- sources$Macroeconomic
  assets <- sources$Balance[["Total assets"]] / 1e6
  liabilities <- sources$Balance[["Total liabilities"]] / 1e6
  trading_assets <- sources$Balance[["Trading assets"]] / 1e6
  log_vix <- log(macro[["Market Volatility Index (Level)"]])
  short <- macro[["3-month Treasury rate"]]
  spread <- macro[["10-year Treasury yield"]] - short
  macro_full <- read.csv("2025-Table_1A_Historic_Domestic.csv", nrows = 194L, check.names = FALSE)
  short_full <- macro_full[["3-month Treasury rate"]]
  prior_short <- short_full[seq.int(match(q[1L], macro_full$Date) - 4L,
                                    match(q[1L], macro_full$Date) - 1L)]
  cre <- macro[["Commercial Real Estate Price Index (Level)"]]
  equity <- macro[["Dow Jones Total Stock Market Index (Level)"]]
  stopifnot(all(is.finite(c(assets, liabilities, short, spread, cre, equity))))
  gaps <- read.csv("results/ppnr_component_output_gaps_training/indicators.csv", check.names = FALSE)
  stopifnot(identical(gaps$Quarter, q))

  macro_dir <- "data_splits/training_macro"
  c_raw <- read.csv(file.path(macro_dir, "cycle_indicators/NFCICREDIT.csv"))
  credit <- with(c_raw, tapply(NFCICREDIT, quarter(observation_date), mean))
  controls <- data.frame(
    Credit = unname(credit[q]), Vacancies = gaps[["Log vacancies per unemployed"]],
    Wages = gaps[["Financial wage growth"]]
  )
  real_raw <- read.csv(file.path(macro_dir, "output_gap_indicators/GDPC1.csv"))
  nominal_raw <- read.csv(file.path(macro_dir, "cycle_indicators/GDP.csv"))
  stopifnot(max(as.Date(real_raw$observation_date)) <= as.Date("2024-06-30"),
            max(as.Date(nominal_raw$observation_date)) <= as.Date("2024-06-30"),
            max(as.Date(c_raw$observation_date)) <= as.Date("2024-06-30"))
  real_log <- 100 * log(real_raw$GDPC1)
  nominal_log <- 100 * log(nominal_raw$GDP)
  pos <- match(q, quarter(real_raw$observation_date))
  nominal_pos <- match(q, quarter(nominal_raw$observation_date))
  stopifnot(!anyNA(c(pos, nominal_pos)), all(diff(pos) == 1L), all(diff(nominal_pos) == 1L))
  real_yoy <- (real_log - lagged(real_log, 4L))[pos]
  nominal_growth <- difference(nominal_log)[nominal_pos]

  # Hamilton (2018): predict x[t] from x[t-8] through x[t-11].
  # Each historical residual uses only coefficients fitted before t.
  ham_predictors <- function(x) {
    cbind(Intercept = 1, L8 = lagged(x, 8L), L9 = lagged(x, 9L),
          L10 = lagged(x, 10L), L11 = lagged(x, 11L))
  }
  hx <- ham_predictors(real_log)
  ham_fit <- function(i) fit(hx[seq.int(12L, i), ], real_log[seq.int(12L, i)])
  gap_times <- seq.int(min(pos) - 4L, max(pos))
  gap_with_history <- vapply(gap_times, function(i) real_log[i] - sum(hx[i, ] * ham_fit(i - 1L)), 0.0)
  ham_gap <- tail(gap_with_history, length(q))
  activity <- data.frame(
    Hamilton = ham_gap, Hamilton_YoY = tail(gap_with_history - lagged(gap_with_history, 4L), length(q)),
    Growth_gap = real_yoy - 100 * log(1.02)
  )

  raw <- read.csv("y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv", nrows = length(q))
  stopifnot(identical(quarter(raw$ReportDate), q), all(raw$RSSD_ID == 2162966))
  quarterly_y9c <- function(code) {
    value <- raw[[code]] / 1e6
    ifelse(endsWith(q, "Q1"), value, difference(value))
  }
  trading <- quarterly_y9c("BHCKA220")
  fees <- quarterly_y9c("BHCKC888") + quarterly_y9c("BHCKC886")
  compensation <- quarterly_y9c("BHCK4135")
  residual_income <- y$NIR - trading - fees
  residual_expense <- y$NIE - compensation
  stopifnot(all(is.finite(c(trading, fees, compensation))), all(fees > 0), all(trading_assets > 0))

  archived <- read.csv("results/ppnr_frozen_nir_gdp_gap/forecasts.csv")
  archived <- archived[archived$GDP_Path == "Projected", ]
  saved_hybrid <- read.csv("results/ppnr_component_repeat_training/assembled_model_forecasts.csv")
  saved_hybrid <- saved_hybrid[saved_hybrid$Strategy == "Repeat both interest lines + compact non-interest", ]
  stopifnot(max(archived$Target) == "2024 Q2", max(saved_hybrid$Target) == "2024 Q2")
  origins <- match(unique(saved_hybrid$Origin[saved_hybrid$Lead == 9L]), q)
  stopifnot(identical(origins, seq.int(34L, 53L)))

  forecast_ols_change <- function(level, x, future, rows, blend = FALSE, penalty = 0) {
    dy <- difference(level)
    x <- cbind(Intercept = 1, Own_lag = lagged(dy)[rows], x)
    beta <- fit(x, dy[rows], penalty)
    # Keep recursive quarterly changes stable in challengers.
    ar <- max(-.95, min(.95, beta[["Own_lag"]]))
    drive <- beta[["Intercept"]] + drop(as.matrix(future) %*% beta[colnames(future)])
    increments <- numeric(length(drive))
    previous <- tail(dy, 1L)
    for (h in seq_along(drive)) {
      previous <- drive[h] + ar * previous
      increments[h] <- previous
    }
    level_path <- tail(level, 1L) + cumsum(increments)
    if (blend) (level_path + mean(tail(level, 8L))) / 2 else level_path
  }
  interest_path <- function(o, hypothetical_short, hypothetical_spread, variant) {
    rows <- seq.int(o - window + 1L, o)
    historical_short <- short[seq_len(o)]
    path_short <- c(historical_short, hypothetical_short)
    path_spread <- c(spread[seq_len(o)], hypothetical_spread)
    state <- function(x) pmax(-1, pmin(1, (x - lagged(x, 4L)) / .50))
    projection <- function(level, exposure) {
      ratio <- 400 * level[seq_len(o)] / exposure[seq_len(o)]
      regressors <- cbind(Short = path_short, Spread = path_spread)
      if (variant == "State-dependent pass-through") {
        regressors <- cbind(regressors, Rate_cycle = tail(state(c(prior_short, path_short)), length(path_short)))
      }
      x <- cbind(Intercept = 1, Own_lag = lagged(ratio)[rows], regressors[rows, , drop = FALSE])
      beta <- fit(x, ratio[rows], penalty = if (ncol(x) > 4L) .15 else .03)
      ar <- max(0, min(.95, beta[["Own_lag"]]))
      state <- ratio[o]
      future <- numeric(horizon)
      # Preserve the observed last level and let the estimated repricing speed
      # govern convergence to the new macro-implied path.
      at_origin <- drop(regressors[o, , drop = FALSE] %*% beta[colnames(regressors)])
      future_driver <- drop(tail(regressors, horizon) %*% beta[colnames(regressors)])
      for (h in seq_len(horizon)) {
        state <- ratio[o] + ar * (state - ratio[o]) + future_driver[h] - at_origin
        future[h] <- state
      }
      future * exposure[o] / 400
    }
    data.frame(II = projection(y$II, assets), IE = projection(y$IE, liabilities))
  }

  one_origin <- function(o) {
    rows <- seq.int(o - window + 1L, o)
    known <- seq_len(o - 1L)
    h <- seq_len(horizon)
    target <- o + h
    origin <- q[o]
    rate_paths <- list(
      "Flat short rate" = rep(short[o], horizon),
      "AR(1) short rate" = pmax(0, ar_path(short[seq_len(o)], horizon)),
      "Rate path to 2.5%" = 2.5 + (short[o] - 2.5) * .85 ^ h
    )
    rate_path <- rate_paths[["Rate path to 2.5%"]]
    spread_path <- rep(spread[o], horizon)
    nominal_future <- ar_path(nominal_growth[known], horizon + 1L)
    real_future <- ar_path(difference(real_log)[pos[known]], horizon + 1L, p = 2L)
    recent_log <- real_log[seq_len(pos[o - 1L])]
    gdp_path <- c(recent_log, tail(recent_log, 1L) + cumsum(real_future))
    ham_future <- tail(gdp_path, horizon + 1L) -
      drop(tail(ham_predictors(gdp_path), horizon + 1L) %*% ham_fit(pos[o - 1L]))
    yoy_future <- tail(gdp_path - lagged(gdp_path, 4L), horizon + 1L)
    ham_yoy <- tail(c(ham_gap[known], ham_future) - lagged(c(ham_gap[known], ham_future), 4L), horizon + 1L)
    drivers <- data.frame(Hamilton = head(ham_future, -1L),
                          Hamilton_YoY = head(ham_yoy, -1L),
                          Growth_gap = head(yoy_future, -1L) - 100 * log(1.02))
    stopifnot(nrow(drivers) == horizon)

    cre_growth <- growth(cre)
    spread_growth <- difference(spread)
    cre_fit_rows <- cbind(Intercept = 1, Own = lagged(cre_growth)[rows],
                          GDP = lagged(nominal_growth)[rows],
                          Spread = lagged(spread_growth)[rows])
    beta <- fit(cre_fit_rows, cre_growth[rows], penalty = .10)
    cre_macro <- rep(NA_real_, horizon)
    previous <- cre_growth[o]
    spread_changes <- c(spread_growth[o], diff(c(spread[o], spread_path)))[h]
    for (i in h) {
      previous <- beta["Intercept"] + max(-.9, min(.9, beta["Own"])) * previous +
        beta["GDP"] * nominal_future[i] + beta["Spread"] * spread_changes[i]
      cre_macro[i] <- previous
    }
    cre_paths <- list(
      "Flat CRE" = rep(cre[o], horizon),
      "Historical CRE drift" = cre[o] * exp(h * mean(cre_growth[rows]) / 100),
      "CRE growth AR(1)" = cre[o] * exp(cumsum(ar_path(cre_growth[seq_len(o)], horizon)) / 100),
      "CRE tracks nominal GDP" = cre[o] * exp(cumsum(nominal_future[-1L]) / 100),
      "CRE activity and spread model" = cre[o] * exp(cumsum(cre_macro) / 100)
    )
    expense <- lapply(cre_paths, function(path) {
      forecast_ols_change(y$NIE[seq_len(o)],
        cbind(CRE = difference(cre)[rows]), cbind(CRE = diff(c(cre[o], path))), rows)
    })
    x <- cbind(Equity = growth(equity)[rows], as.matrix(controls[rows - 1L, ]))
    future <- cbind(Equity = 0, as.matrix(as.data.frame(lapply(controls[known, ], ar_path,
                                                               steps = horizon, p = 2L))))
    rev <- list("Replicated frozen credit and labor" =
      forecast_ols_change(y$NIR[seq_len(o)], x, future, rows, blend = TRUE))
    for (v in names(activity)) {
      rev[[paste("Revenue +", v)]] <- forecast_ols_change(y$NIR[seq_len(o)],
        cbind(x, activity[rows - 1L, v, drop = FALSE]),
        cbind(future, drivers[v]), rows, blend = TRUE)
    }
    # An observed, forecasted regime with a single interaction. Positive and
    # negative GDP gaps can have different slopes, with a shared own lag.
    regime <- pmin(0, activity$Growth_gap)
    predicted_regime <- pmin(0, drivers$Growth_gap)
    rev[["Revenue + asymmetric GDP gap"]] <- forecast_ols_change(y$NIR[seq_len(o)],
      cbind(x, Growth_gap = activity$Growth_gap[rows - 1L], Slack = regime[rows - 1L]),
      cbind(future, Growth_gap = drivers$Growth_gap, Slack = predicted_regime),
      rows, blend = TRUE, penalty = .10)

    archived_rev <- function(label) {
      path <- archived[archived$Origin == origin & archived$Model == label, ]
      stopifnot(identical(path$Target, q[target]))
      path$Forecast_USD_bn
    }
    rev[["Published projected 2% GDP gap"]] <- archived_rev("2% trend gap year-on-year change")
    gdp_average <- .5 * (rev[["Revenue + Hamilton"]] + rev[["Published projected 2% GDP gap"]])
    # Adapt the supervisory model's component-to-balance ratios and market inputs
    # to public Y-9C figures. Additional growth tests are explicit model variants.
    trading_ratio <- 100 * trading / trading_assets
    trade_regressors <- cbind(Intercept = 1, Lag = lagged(trading_ratio)[rows],
                              Equity_return = growth(equity)[rows], VIX = log_vix[rows])
    trading_beta <- fit(trade_regressors, trading_ratio[rows], penalty = .05)
    market_return <- mean(growth(equity)[rows])
    vix_future <- ar_path(log_vix[seq_len(o)], horizon)
    trade_path <- numeric(horizon)
    prev <- trading_ratio[o]
    for (i in h) {
      prev <- trading_beta["Intercept"] + max(-.9, min(.9, trading_beta["Lag"])) * prev +
        trading_beta["Equity_return"] * market_return + trading_beta["VIX"] * vix_future[i]
      trade_path[i] <- prev * trading_assets[o] / 100
    }
    fee_path <- exp(forecast_ols_change(log(fees[seq_len(o)]),
      cbind(GDP = activity$Hamilton[rows - 1L], Equity_return = growth(equity)[rows]),
      cbind(GDP = drivers$Hamilton, Equity_return = rep(market_return, horizon)),
      rows, penalty = .10))
    split_revenue <- trade_path + fee_path + mean(tail(residual_income[seq_len(o)], 4L))
    projected_revenue <- .5 * (split_revenue + gdp_average)
    comp_path <- function(revenue) {
      forecast_ols_change(compensation[seq_len(o)],
        cbind(Revenue = difference(y$NIR)[rows], Wages = controls$Wages[rows - 1L]),
        cbind(Revenue = diff(c(y$NIR[o], revenue)), Wages = future[, "Wages"]),
        rows, penalty = .10)
    }
    split_comp <- comp_path(split_revenue)
    ensemble_comp <- comp_path(projected_revenue)
    other_cost <- mean(tail(residual_expense[seq_len(o)], 4L))
    stopifnot(max(abs(rev[[1L]] - archived_rev("Frozen cycle model"))) < 1e-6)
    orig <- saved_hybrid[saved_hybrid$Origin == origin, ]
    stopifnot(identical(orig$Target, q[target]), max(abs(expense[[1L]] - orig$Forecast_NIE)) < 1e-6)
    frozen_interest <- y[rep(o, horizon), c("II", "IE")]
    rate_sensitive <- interest_path(o, rate_path, spread_path, "Common pass-through")
    regime_sensitive <- interest_path(o, rate_path, spread_path, "State-dependent pass-through")
    damp_net <- function(path, weight) {
      gross_midpoint <- (path$II + path$IE) / 2
      net <- (1 - weight) * (y$II[o] - y$IE[o]) + weight * (path$II - path$IE)
      data.frame(II = gross_midpoint + net / 2, IE = gross_midpoint - net / 2)
    }
    row <- function(model, path, actual, series) {
      data.frame(Model = model, Series = series, Origin = origin, Target = q[target],
                 Lead = h, Forecast = path, Actual = actual, row.names = NULL)
    }
    bundle <- function(model, interest, nir, nie) {
      path <- list(II = interest$II, IE = interest$IE, NIR = nir, NIE = nie)
      add_nets <- function(k) {
        k$NII <- k$II - k$IE
        k$Net_Noninterest <- k$NIR - k$NIE
        k$PPNR <- k$NII + k$Net_Noninterest
        k
      }
      path <- add_nets(path)
      actual <- add_nets(y[target, ])
      do.call(rbind, lapply(names(path), function(k) row(model, path[[k]], actual[[k]], k)))
    }
    baseline <- bundle("Repeat last PPNR", frozen_interest, rep(y$NIR[o], horizon), rep(y$NIE[o], horizon))
    hybrid <- bundle("Archived repeat-interest hybrid", frozen_interest, orig$Forecast_NIR, orig$Forecast_NIE)
    rate_ref <- list()
    for (v in names(rev)) {
      rate_ref[[v]] <- bundle(v, frozen_interest, rev[[v]], expense[["Flat CRE"]])
    }
    cre_results <- lapply(names(cre_paths), function(v) {
      rbind(row(v, cre_paths[[v]], cre[target], "CRE"),
            bundle(v, frozen_interest, rev[["Published projected 2% GDP gap"]], expense[[v]]))
    })
    full <- list(
      bundle("Dynamic gross rates + GDP gap", rate_sensitive, rev[["Published projected 2% GDP gap"]], expense[["Flat CRE"]]),
      bundle("Rate regime + GDP gap", regime_sensitive, rev[["Published projected 2% GDP gap"]], expense[["Flat CRE"]]),
      bundle("Rate regime + asymmetric GDP + model CRE", regime_sensitive,
             rev[["Revenue + asymmetric GDP gap"]], expense[["CRE activity and spread model"]]),
      bundle("Rate regime + Hamilton GDP + GDP-led CRE", regime_sensitive,
             rev[["Revenue + Hamilton"]], expense[["CRE tracks nominal GDP"]]),
      bundle("Hamilton / 2% GDP gap forecast average", frozen_interest,
             gdp_average, expense[["Flat CRE"]]),
      bundle("Hamilton + 25% modeled net interest", damp_net(rate_sensitive, .25),
             rev[["Revenue + Hamilton"]], expense[["Flat CRE"]]),
      bundle("Hamilton + fixed net, moving gross interest", damp_net(rate_sensitive, 0),
             rev[["Revenue + Hamilton"]], expense[["Flat CRE"]]),
      bundle("Split cyclical fee, trading and labor", frozen_interest, split_revenue, split_comp + other_cost),
      bundle("Split revenue with compact expense", frozen_interest, split_revenue, expense[["Flat CRE"]]),
      bundle("Revenue forecast average with wage model", frozen_interest, projected_revenue,
             ensemble_comp + other_cost),
      rbind(row("Split cyclical fee, trading and labor", fee_path, fees[target], "Fees"),
            row("Split cyclical fee, trading and labor", trade_path, trading[target], "Trading"),
            row("Split cyclical fee, trading and labor", split_comp, compensation[target], "Compensation"),
            row("Revenue forecast average with wage model", ensemble_comp, compensation[target], "Compensation"),
            row("Repeat last PPNR", rep(fees[o], horizon), fees[target], "Fees"),
            row("Repeat last PPNR", rep(trading[o], horizon), trading[target], "Trading"),
            row("Repeat last PPNR", rep(compensation[o], horizon), compensation[target], "Compensation"))
    )
    rate_results <- lapply(names(rate_paths), function(v) {
      row(v, rate_paths[[v]], short[target], "Short_rate")
    })
    shocks <- do.call(rbind, lapply(c(-1, 1), function(shock) {
      # Parallel Treasury shock. When the short rate is near zero, the cut is
      # limited by the floor and is reported at its actual applied magnitude.
      shifted_rate <- pmax(0, rate_path + shock)
      common <- interest_path(o, shifted_rate, spread_path, "Common pass-through")
      switching <- interest_path(o, shifted_rate, spread_path, "State-dependent pass-through")
      shock_row <- function(base, shift, model) {
        ii <- shift$II - base$II
        ie <- shift$IE - base$IE
        data.frame(Model = model, Origin = origin, Lead = h, Requested_shock_pp = shock,
                   Applied_short_move_pp = shifted_rate - rate_path, II_change_USD_bn = ii,
                   IE_change_USD_bn = ie, NII_change_USD_bn = ii - ie)
      }
      rbind(shock_row(rate_sensitive, common, "Common pass-through"),
            shock_row(regime_sensitive, switching, "State-dependent pass-through"))
    }))
    list(
      forecast = rbind(baseline, hybrid, do.call(rbind, rate_ref), do.call(rbind, cre_results),
                       do.call(rbind, full), do.call(rbind, rate_results)),
      sensitivity = shocks
    )
  }

  runs <- lapply(origins, one_origin)
  forecasts <- do.call(rbind, lapply(runs, `[[`, "forecast"))
  sensitivities <- do.call(rbind, lapply(runs, `[[`, "sensitivity"))
  stopifnot(!anyDuplicated(forecasts[c("Model", "Series", "Origin", "Target")]),
            all(is.finite(forecasts$Forecast)), max(forecasts$Target) == "2024 Q2")
  forecasts$Error <- forecasts$Forecast - forecasts$Actual
  forecasts$APE <- ifelse(abs(forecasts$Actual) > 1e-8, 100 * abs(forecasts$Error / forecasts$Actual), NA_real_)
  groups <- list("All 20" = rep(TRUE, nrow(forecasts)),
                 "All 20, Q7–9" = forecasts$Lead >= 7L,
                 "Earlier 13" = forecasts$Origin < "2020 Q3",
                 "Later seven" = forecasts$Origin >= "2020 Q3",
                 "Later seven, Q7–9" = forecasts$Origin >= "2020 Q3" & forecasts$Lead >= 7L)
  summarise <- function(rows) {
    groups <- split(rows, list(rows$Series, rows$Model), drop = TRUE)
    do.call(rbind, lapply(groups, function(d) {
      data.frame(Model = d$Model[1L], Series = d$Series[1L],
                 Origins = length(unique(d$Origin)), Cells = nrow(d),
                 MAPE = mean(d$APE, na.rm = TRUE), MAE = mean(abs(d$Error)), Bias = mean(d$Error))
    }))
  }
  scores <- do.call(rbind, lapply(names(groups), function(label) {
    cbind(Group = label, summarise(forecasts[groups[[label]], ]), row.names = NULL)
  }))
  by_lead <- do.call(rbind, lapply(seq_len(horizon), function(i) {
    cbind(Lead = i, summarise(forecasts[forecasts$Lead == i, ]), row.names = NULL)
  }))
  # Replicate the early selection design: the first five nine-quarter outcomes
  # have completed by 2020 Q3, the first later forecast origin.
  pp <- subset(forecasts, Series == "PPNR")
  early_labels <- q[head(origins, 5L)]
  stopifnot(max(pp$Target[pp$Origin %in% early_labels]) <= q[tail(origins, 7L)[1L]])
  fixed_families <- c("Repeat last PPNR", "Archived repeat-interest hybrid",
    "Replicated frozen credit and labor", "Published projected 2% GDP gap", "Revenue + Hamilton",
    "Hamilton / 2% GDP gap forecast average", "Hamilton + 25% modeled net interest")
  early <- subset(pp, Origin %in% early_labels & Model %in% fixed_families)
  early_scores <- summarise(early)[, c("Model", "MAPE", "MAE")]
  names(early_scores)[-1L] <- c("Early_5_MAPE", "Early_5_MAE")
  later_scores <- subset(scores, Group == "Later seven" & Series == "PPNR" &
                          Model %in% fixed_families)[, c("Model", "MAPE", "MAE")]
  names(later_scores)[-1L] <- c("Later_7_MAPE", "Later_7_MAE")
  chronological <- merge(early_scores, later_scores, by = "Model")
  chronological <- chronological[order(chronological$Early_5_MAPE), ]
  write.csv(chronological, file.path(out, "chronological_selection.csv"), row.names = FALSE)
  write.csv(sensitivities, file.path(out, "interest_rate_sensitivities.csv"), row.names = FALSE)
  write.csv(forecasts, file.path(out, "forecasts.csv"), row.names = FALSE)
  write.csv(scores, file.path(out, "scores.csv"), row.names = FALSE)
  write.csv(by_lead, file.path(out, "scores_by_horizon.csv"), row.names = FALSE)
  write.csv(data.frame(Estimation_runs = fit_count, Origins = length(origins),
                       Horizon = horizon, Training_end = tail(q, 1L), Holdout_used = FALSE),
            file.path(out, "run_summary.csv"), row.names = FALSE)
  cat(fit_count, "fits across", length(origins), "origins\n")
  print(subset(scores, Group == "All 20" & Series == "PPNR")[, c("Model", "MAPE", "MAE", "Bias")],
        row.names = FALSE, digits = 4)
}
main()

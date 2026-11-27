# Evaluate the frozen model roster. The first forecast is fitted only on
# training data. Each subsequent origin receives a physically sliced history.
source("Selected_OLS_forecaster.R")
vintage <- new.env()
vintage$vintage_read_only <- TRUE
sys.source("Run_PPNR_vintage_rates_noninterest.R", envir = vintage)
fund <- vintage$fund
window <- fund$window
out <- file.path("results", "ppnr_rolling_holdout")
outcome_cols <- c(II = "Total interest income", IE = "Total interest expense",
                  NIR = "Total noninterest income", NIE = "Total noninterest expense")
models <- c("Last observed PPNR", "Anchored NII + trailing four",
            "Anchored NII + compact half", "Anchored NII + split",
            "Corrected selected OLS AR1", "Corrected selected OLS last value", "Legacy frozen VAR")
train <- fund$history
test <- read.csv("data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv", check.names = FALSE)
raw <- rbind(train, test)
date <- as.Date(raw$Date)
year <- as.integer(format(date, "%Y"))
quarter <- 1L + (as.integer(format(date, "%m")) - 1L) %/% 3L
quarters <- paste(year, paste0("Q", quarter))
n_train <- nrow(train)
stopifnot(n_train == 62L, nrow(test) == 9L, quarters[n_train] == "2024 Q2",
          tail(quarters, 1L) == "2026 Q3", all(diff(4L * year + quarter) == 1L))
y <- setNames(raw[unname(outcome_cols)] / 1e6, names(outcome_cols))
y$NII <- with(y, II - IE)
y$PPNR <- with(y, NII + NIR - NIE)
stopifnot(max(abs(y$PPNR - raw$PPNR / 1e6)) < 1e-9)

# Validate the saved outcomes from the archived regulatory source by
# converting year-to-date flows to quarterly amounts.
archive <- read.csv("y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv", nrows = nrow(raw))
stopifnot(identical(archive$ReportDate, raw$Date), all(archive$RSSD_ID == 2162966))
quarterly <- function(code) {
  amount <- archive[[code]] / 1e6
  ans <- amount - c(NA_real_, head(amount, -1L))
  ans[quarter == 1L] <- amount[quarter == 1L]
  ans
}
for (col in names(outcome_cols)) {
  code <- c(II = "BHCK4107", IE = "BHCK4073", NIR = "BHCK4079", NIE = "BHCK4093")[[col]]
  stopifnot(max(abs(y[[col]] - quarterly(code))) < 1e-9)
}
origins <- seq.int(n_train, nrow(raw) - 4L)
end_fit <- max(origins)
balance <- read.csv("Morgan_Stanley_Balance_Sheet.csv", nrows = end_fit, check.names = FALSE)
stopifnot(identical(balance$Date, quarters[seq_len(end_fit)]),
          all(balance[["Total assets"]] == archive$BHCK2170[seq_len(end_fit)]))
append_macro <- read.csv(file.path("data_splits", "rolling_test_inputs",
  "fed_2026_historic_2024Q3_2025Q3.csv"), check.names = FALSE)
stopifnot(all(append_macro[["Scenario Name"]] == "Actual"),
          identical(append_macro$Date, quarters[(n_train + 1L):end_fit]))
macro <- rbind(fund$inputs$Macroeconomic, append_macro[names(fund$inputs$Macroeconomic)])

# Inverse transformations and lag orders are frozen to the earlier VAR
# manifest. Record roots at each fit even when the saved specification is unstable.
predict_var <- function(d, features, h) {
  z <- data.frame(d_II = fund$change(d$II), ddlog_IE = fund$change(fund$change(log(d$IE))),
    d_Term_Spread = fund$change(features$Term), d_BBB_Spread = fund$change(features$Spread),
    d_NIR = fund$change(d$NIR), g_NIE = fund$change(log(d$NIE)),
    d_Rate_10Y = fund$change(features$Short + features$Term))
  interest <- vars::VAR(tail(z[1:4], window), p = 2L, type = "const")
  other <- vars::VAR(tail(z[5:7], window), p = 3L, type = "const")
  f <- predict(interest, n.ahead = h)$fcst
  g <- predict(other, n.ahead = h)$fcst
  out <- data.frame(II = tail(d$II, 1L) + cumsum(f$d_II[, 1L]),
    IE = exp(tail(log(d$IE), 1L) + cumsum(tail(diff(log(d$IE)), 1L) + cumsum(f$ddlog_IE[, 1L]))),
    NIR = tail(d$NIR, 1L) + cumsum(g$d_NIR[, 1L]),
    NIE = exp(tail(log(d$NIE), 1L) + cumsum(g$g_NIE[, 1L])))
  list(Forecast = out, Interest_Root = max(Mod(vars::roots(interest))),
       Noninterest_Root = max(Mod(vars::roots(other))))
}

# Initialize the existing forecast functions using quarters through this
# origin only. Company values inside each forecast are held at the origin
# or forecast recursively, depending on the fixed specification.
prepare <- function(o) {
  rows <- seq_len(o)
  d <- y[rows, , drop = FALSE]
  b <- balance[rows, , drop = FALSE]
  m <- macro[rows, , drop = FALSE]
  liability <- function(k) b[[k]] / 1e6
  fund$ending <- data.frame(
    Wholesale = liability("Trading liabilities") + liability("Other borrowed money"),
    BorrowedOnly = liability("Other borrowed money"), Repo = liability("Repos"),
    Assets = liability("Total assets"), Deposits = liability("Interest-bearing domestic deposits") +
      liability("Interest-bearing foreign deposits"))
  fund$average <- (fund$ending + lapply(fund$ending, fund$lag1)) / 2
  fund$average[1L, ] <- fund$ending[1L, ]
  d$Repo <- quarterly("BHCK4180")[rows]
  d$SubDebt <- quarterly("BHCK4397")[rows]
  d$TradingBorrowing <- quarterly("BHCK4185")[rows]
  d$SignedOther <- quarterly("BHCK4398")[rows]
  d$Deposits <- with(d, IE - Repo - SubDebt - TradingBorrowing - SignedOther)
  fund$series <- d
  fund$observed <- fund$features(m)
  fund$rate <- list(Line = 400 * d$TradingBorrowing / fund$average$Wholesale,
    Signed = 400 * d$SignedOther / fund$average$Wholesale,
    Combined = 400 * (d$TradingBorrowing + d$SignedOther) / fund$average$Wholesale,
    Deposits = 400 * d$Deposits / fund$average$Deposits,
    NetInterest = 400 * d$NII / fund$average$Assets)
  vintage$macro <- m
  vintage$y <- d
  vintage$trade <- quarterly("BHCKA220")[rows]
  vintage$fees <- (quarterly("BHCKC888") + quarterly("BHCKC886"))[rows]
  vintage$comp <- quarterly("BHCK4135")[rows]
  vintage$rest_income <- d$NIR - vintage$trade - vintage$fees
  vintage$other_cost <- d$NIE - vintage$comp
  vintage$eq_return <- fund$change(log(m[[vintage$eq_index]]))
  vintage$log_vix <- log(m[[vintage$vix]])
  vintage$vix_anchor <- vintage$trail4(vintage$log_vix)
  vintage$trade_base <- vintage$trail4(vintage$trade)
  list(Outcomes = d, Balance = b, Macro = m)
}
compact <- function(y, driver, h) {
  dy <- fund$change(y)
  o <- length(y)
  ix <- seq.int(o - window + 1L, o)
  b <- stats::lm.fit(cbind(1, driver[ix], fund$lag1(dy)[ix]), dy[ix])$coefficients
  stopifnot(all(is.finite(b)), abs(b[3L]) < 1)
  # The anchored macro path changes yields only. Future equity and CRE
  # levels stay flat, so their future first differences are zero.
  change <- tail(dy, 1L)
  est <- numeric(h)
  for (i in seq_len(h)) {
    change <- b[1L] + b[3L] * change
    est[i] <- change
  }
  y[o] + cumsum(est) / 2
}
components <- names(outcome_cols)
forecast_origin <- function(o) {
  ctx <- prepare(o)
  d <- ctx$Outcomes
  h <- nrow(y) - o
  fit <- fund$estimate_at_origin(o)
  rates <- head(fund$macro_path(o, "Anchored", macro_history = ctx$Macro), h)
  stopifnot(nrow(rates) == h, all(is.finite(as.matrix(rates))))
  interest <- fund$funding_paths(o, fit, rates)
  build <- function(nir, nie) data.frame(II = interest$RateMarginNII + interest$TotalMerged,
    IE = interest$TotalMerged, NIR = nir, NIE = nie)
  split <- vintage$noninterest_path(o, vintage$noninterest_fit(o), ctx$Macro[rep(o, h), ])
  choose_ols <- selected_ols_forecaster(d[components] * 1e6, ctx$Macro, ctx$Balance, window)
  var <- predict_var(d, fund$observed, h)
  choices <- setNames(list(
    d[rep(o, h), components],
    build(mean(tail(d$NIR, 4L)), mean(tail(d$NIE, 4L))),
    build(compact(d$NIR, 100 * vintage$eq_return, h),
          compact(d$NIE, fund$change(ctx$Macro[["Commercial Real Estate Price Index (Level)"]]), h)),
    build(split$NIR, split$NIE),
    choose_ols(o, "AR1", h) / 1e6,
    choose_ols(o, "LastValue", h) / 1e6,
    var$Forecast), models)
  paths <- do.call(rbind, lapply(names(choices), function(label) {
    values <- choices[[label]]
    names(values) <- paste0("Forecast_", components)
    values$Forecast_NII <- with(values, Forecast_II - Forecast_IE)
    values$Forecast_PPNR <- with(values, Forecast_NII + Forecast_NIR - Forecast_NIE)
    data.frame(Origin = quarters[o], Model = label, Lead = seq_len(h),
               Target = quarters[o + seq_len(h)], values, row.names = NULL)
  }))
  checks <- data.frame(Origin = quarters[o], Fit_Start = quarters[o - window + 1L],
    Fit_End = quarters[o], Macro_Through = tail(ctx$Macro$Date, 1L), Max_Horizon = h,
    VAR_Interest_Root = var$Interest_Root,
    VAR_Noninterest_Root = var$Noninterest_Root)
  list(Paths = paths, Checks = checks)
}
forecasts <- lapply(origins, forecast_origin)
paths <- do.call(rbind, lapply(forecasts, `[[`, "Paths"))
checks <- do.call(rbind, lapply(forecasts, `[[`, "Checks"))
span <- c(components, "NII", "PPNR")
stopifnot(nrow(paths) == length(models) * sum(4:9),
          !anyDuplicated(paths[c("Model", "Origin", "Lead")]),
          all(paths$Target > paths$Origin), identical(checks$Origin, checks$Macro_Through),
          all(is.finite(as.matrix(paths[paste0("Forecast_", span)]))))

# At the original origin this implementation must reproduce the archived
# legacy VAR, including its known stability problem.
reference <- read.csv(file.path("results", "ppnr_holdout_var_composite_20261120",
                               "ppnr_9q_holdout_component_and_total_forecasts.csv"))
legacy <- subset(paths, Origin == "2024 Q2" & Model == "Legacy frozen VAR")
stopifnot(identical(legacy$Target, reference$Quarter))
for (col in span) {
  stopifnot(max(abs(legacy[[paste0("Forecast_", col)]] -
                    reference[[paste0("Forecast_", col, "_Billions")]])) < 1e-8)
}

# Join actuals only after forecasts have been constructed. For each horizon,
# score all origins with a complete path of that length, with equal weights.
actual <- y[match(paths$Target, quarters), span]
names(actual) <- paste0("Actual_", span)
paths <- cbind(paths, actual)
score <- function(d, target) {
  actual <- d[[paste0("Actual_", target)]]
  error <- d[[paste0("Forecast_", target)]] - actual
  data.frame(Series = target, MAPE = if (any(actual == 0)) NA_real_ else mean(100 * abs(error / actual)),
    MAE_USD_bn = mean(abs(error)), Bias_USD_bn = mean(error), RMSE_USD_bn = sqrt(mean(error^2)))
}
groups <- list()
origin_scores <- list()
for (h in 4:9) {
  eligible <- checks$Origin[checks$Max_Horizon >= h]
  z <- paths[paths$Origin %in% eligible & paths$Lead <= h, ]
  for (d in split(z, z$Model)) {
    groups[[length(groups) + 1L]] <- data.frame(Horizon = h, Model = d$Model[1L],
      Origins = length(eligible), Errors = nrow(d), Unique_Quarters = length(unique(d$Target)),
      do.call(rbind, lapply(span, function(t) score(d, t))))
    for (by_origin in split(d, d$Origin)) {
      origin_scores[[length(origin_scores) + 1L]] <- data.frame(Horizon = h,
        Model = d$Model[1L], Origin = by_origin$Origin[1L],
        First_Target = by_origin$Target[1L], Last_Target = tail(by_origin$Target, 1L),
        score(by_origin, "PPNR"))
    }
  }
}
scores <- do.call(rbind, groups)
by_origin <- do.call(rbind, origin_scores)
stopifnot(all(scores$Origins == 10L - scores$Horizon),
          all(scores$Errors == scores$Horizon * scores$Origins))
frozen_train <- read.csv(file.path("results", "ppnr_vintage_rates_noninterest", "noninterest_scores.csv"))
train_wanted <- c("Anchored NII + trailing four" = "Trailing four mean",
  "Anchored NII + compact half" = "Previous compact, half change",
  "Anchored NII + split" = "Split income and expense")
scope <- subset(frozen_train, Scope == "All" & Method == "Projected market" & Target == "PPNR")
training <- data.frame(Model = names(train_wanted), MAPE = scope$MAPE[match(train_wanted, scope$Model)])
training <- rbind(data.frame(Model = "Last observed PPNR", MAPE = scope$Last_PPNR_MAPE[1L]), training)
old_ols <- read.csv("results/selected_ols_training_timing_v2/scores.csv")
old_ppnr <- subset(old_ols, Target == "PPNR")
training <- rbind(training, data.frame(Model = models[5:6], MAPE = old_ppnr$MAPE_pct[
  match(c("Selected OLS AR1", "Selected OLS LastValue"), old_ppnr$Model)]))
# Score the same frozen VAR on the common training origins. This is a
# composite PPNR MAPE, distinct from its paired training-selection MASE.
train_origins <- seq.int(match("2017 Q2", quarters), n_train - 9L)
var_training <- do.call(rbind, lapply(train_origins, function(o) {
  rows <- seq_len(o)
  v <- predict_var(y[rows, ], fund$features(macro[rows, ]), 9L)
  projected <- with(v$Forecast, II - IE + NIR - NIE)
  data.frame(Origin = quarters[o], Forecast = projected, Actual = y$PPNR[o + 1:9])
}))
stopifnot(length(train_origins) == 20L, all(is.finite(var_training$Forecast)))
training <- rbind(training, data.frame(Model = "Legacy frozen VAR",
  MAPE = with(var_training, mean(100 * abs(Forecast - Actual) / abs(Actual)))))
main <- merge(training, subset(scores, Horizon == 9L & Series == "PPNR",
  c("Model", "MAPE", "MAE_USD_bn", "Bias_USD_bn")), by = "Model", suffixes = c("_Training", "_Test"),
  all.y = TRUE)

dir.create(out, showWarnings = FALSE, recursive = TRUE)
save <- function(x, name) write.csv(x, file.path(out, paste0(name, ".csv")), row.names = FALSE)
save(paths, "all_forecasts")
save(checks, "origin_and_stability_checks")
save(scores, "horizon_scores")
save(by_origin, "origin_horizon_scores")
save(main, "training_vs_nine_quarter_test")
save(var_training, "legacy_var_training_forecasts")
print(main, row.names = FALSE)

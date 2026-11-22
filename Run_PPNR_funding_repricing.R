# Training-only follow-up. Run the presentation candidate script first to
# regenerate the shared benchmark and component forecasts, if necessary.
source("OLS_origin_predictors.R")
outdir <- file.path("results", "ppnr_funding_repricing")
prior_dir <- file.path("results", "ppnr_presentation_candidates")
horizon <- 9L
window <- 32L
fit_count <- 0L

history <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv", check.names = FALSE)
date <- as.Date(history$Date)
quarter <- 1L + (as.integer(format(date, "%m")) - 1L) %/% 3L
quarters <- paste(format(date, "%Y"), paste0("Q", quarter))
n <- nrow(history)
stopifnot(n == 62L, tail(quarters, 1) == "2024 Q2")
inputs <- read_ppnr_origin_sources(quarters)
archive <- read.csv("y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv", nrows = n)
stopifnot(identical(archive$ReportDate, history$Date), all(archive$RSSD_ID == 2162966))
lag1 <- function(x) c(NA_real_, head(x, -1L))
change <- function(x) x - lag1(x)
quarterly <- function(code) {
  amount <- archive[[code]] / 1e6
  increment <- change(amount)
  increment[quarter == 1L] <- amount[quarter == 1L]
  increment
}
series <- data.frame(II = quarterly("BHCK4107"), IE = quarterly("BHCK4073"),
  NIR = quarterly("BHCK4079"), NIE = quarterly("BHCK4093"),
  Repo = quarterly("BHCK4180"), SubDebt = quarterly("BHCK4397"),
  TradingBorrowing = quarterly("BHCK4185"), SignedOther = quarterly("BHCK4398"),
  OtherInterestIncome = quarterly("BHCK4518"))
series$Deposits <- with(series, IE - Repo - SubDebt - TradingBorrowing - SignedOther)
series$NII <- with(series, II - IE)
series$PPNR <- with(series, NII + NIR - NIE)
stopifnot(max(abs(series$PPNR - history$PPNR / 1e6)) < 1e-10)
balance <- function(name) inputs$Balance[[name]] / 1e6
trading <- balance("Trading liabilities")
borrowed <- balance("Other borrowed money")
ending <- data.frame(Wholesale = trading + borrowed, BorrowedOnly = borrowed,
  Repo = balance("Repos"), Assets = balance("Total assets"),
  Deposits = balance("Interest-bearing domestic deposits") +
    balance("Interest-bearing foreign deposits"))
average <- (ending + lapply(ending, lag1)) / 2
average[1L, ] <- ending[1L, ]
stopifnot(all(as.matrix(ending) > 0))
rate <- list()
rate$Line <- with(series, 400 * TradingBorrowing / average$Wholesale)
rate$LineEnding <- with(series, 400 * TradingBorrowing / ending$Wholesale)
rate$LineBorrowedOnly <- with(series, 400 * TradingBorrowing / average$BorrowedOnly)
rate$Signed <- with(series, 400 * SignedOther / average$Wholesale)
rate$Combined <- rate$Line + rate$Signed
rate$Deposits <- with(series, 400 * Deposits / average$Deposits)
rate$NetInterest <- with(series, 400 * NII / average$Assets)
rate$OtherIncome <- with(series, 400 * OtherInterestIncome / average$Wholesale)

features <- function(macro) {
  data.frame(Short = macro[["3-month Treasury rate"]],
             Spread = macro[["BBB corporate yield"]] - macro[["10-year Treasury yield"]],
             Term = macro[["10-year Treasury yield"]] - macro[["3-month Treasury rate"]],
             VIX10 = macro[["Market Volatility Index (Level)"]] / 10)
}
observed <- features(inputs$Macroeconomic)
trading_share <- 100 * trading / ending$Wholesale

# Profile a stable lag coefficient on [0, .95]. At each value estimate
# the intercept and macro slopes. A negative short-rate slope is set to zero
# for clearly gross expense lines by estimating the corresponding reduced model.
profile_fit <- function(y, x, rows, positive_short = FALSE) {
  previous <- lag1(y)[rows]
  response <- y[rows]
  design <- cbind(Intercept = 1, as.matrix(x[rows, , drop = FALSE]))
  estimate <- function(x, y) {
    fit_count <<- fit_count + 1L
    stats::lm.fit(x, y)
  }
  fit_at <- function(phi) {
    fit <- estimate(design, response - phi * previous)
    if (positive_short && fit$coefficients["Short"] < 0) {
      reduced <- estimate(design[, colnames(design) != "Short", drop = FALSE],
                          response - phi * previous)
      fit$coefficients[names(reduced$coefficients)] <- reduced$coefficients
      fit$coefficients["Short"] <- 0
      fit$residuals <- reduced$residuals
    }
    list(phi = phi, coefficients = fit$coefficients, sse = sum(fit$residuals^2))
  }
  grid <- lapply(seq(0, .95, .025), fit_at)
  best <- grid[[which.min(vapply(grid, function(f) f$sse, numeric(1)))]]
  stopifnot(all(is.finite(best$coefficients)))
  best
}
project_rate <- function(y, fit, path, floor_zero = FALSE) {
  design <- cbind(Intercept = 1, as.matrix(path))
  projected <- numeric(nrow(path))
  for (h in seq_along(projected)) {
    y <- fit$phi * y + sum(design[h, names(fit$coefficients)] * fit$coefficients)
    if (floor_zero) y <- max(0, y)
    projected[h] <- y
  }
  projected
}

# Measure speed on each exposure convention, refitting after leaving out 2024
# quarters or ending before the 2022 hikes. These are descriptive fits.
samples <- list("All training" = 2:n,
                "Through 2023 Q4" = 2:match("2023 Q4", quarters),
                "Through 2022 Q1" = 2:match("2022 Q1", quarters),
                "Last 32 training quarters" = (n - window + 1L):n)
repricing_rows <- list()
for (sample in names(samples)) {
  for (spec in c("Line", "LineEnding", "LineBorrowedOnly", "Combined")) {
    for (terms in list("Short", c("Short", "Spread"))) {
      f <- profile_fit(rate[[spec]], observed[terms], samples[[sample]], TRUE)
      elasticity <- unname(f$coefficients["Short"] / (1 - f$phi))
      repricing_rows[[length(repricing_rows) + 1L]] <- data.frame(
        Sample = sample, Measure = spec, Terms = paste(terms, collapse = " + "),
        N = length(samples[[sample]]), Lag = f$phi, First_Quarter_Fraction = 1 - f$phi,
        First_Quarter_Bps_Per_100Bps = 100 * unname(f$coefficients["Short"]),
        Long_Run_Bps_Per_100Bps = 100 * elasticity,
        Half_Life_Quarters = if (f$phi == 0) 0 else log(.5) / log(f$phi))
    }
  }
}
repricing <- do.call(rbind, repricing_rows)

# Changes reduce the effect of shared level trends. The paired income
# diagnostic uses contemporaneous accounting data and never supplies a forecast.
driver_data <- data.frame(SignedChange = change(rate$Signed),
  ShortChange = change(observed$Short), SpreadChange = change(observed$Spread),
  VIX10Change = change(observed$VIX10), ShareChange = change(trading_share),
  OtherIncomeChange = change(rate$OtherIncome), PresentationQ1 = quarters == "2024 Q1")
driver_formulas <- list("Rate only" = SignedChange ~ ShortChange,
  "Macro and mix" = SignedChange ~ ShortChange + SpreadChange + VIX10Change + ShareChange,
  "Matched interest income" = SignedChange ~ ShortChange + OtherIncomeChange,
  "2024 Q1 intervention" = SignedChange ~ ShortChange + SpreadChange + VIX10Change +
    ShareChange + PresentationQ1)
driver_results <- list()
for (sample in c("All training", "Through 2023 Q4")) {
  for (case in names(driver_formulas)) {
    if (sample != "All training" && case == "2024 Q1 intervention") next
    d <- driver_data[samples[[sample]], ]
    f <- stats::lm(driver_formulas[[case]], data = d)
    fit_count <- fit_count + 1L
    se <- sqrt(diag(sandwich::NeweyWest(f, lag = 3L, prewhite = FALSE, adjust = TRUE)))
    beta <- stats::coef(f)
    p_value <- 2 * stats::pt(abs(beta / se), df = df.residual(f), lower.tail = FALSE)
    # There is one presentation-change quarter, so report the fitted pulse
    # descriptively and suppress single-observation inference.
    pulse <- names(beta) == "PresentationQ1TRUE"
    se[pulse] <- NA_real_
    p_value[pulse] <- NA_real_
    driver_results[[length(driver_results) + 1L]] <- data.frame(
      Sample = sample, Specification = case, Predictor = names(beta), Coefficient = unname(beta),
      HAC_SE = unname(se), HAC_p = unname(p_value),
      Adj_R2 = summary(f)$adj.r.squared, N = nobs(f))
  }
}
drivers <- do.call(rbind, driver_results)

prior <- read.csv(file.path(prior_dir, "training_forecasts.csv"))
stopifnot(all(prior$Target_Quarter %in% quarters), all(prior$Origin %in% quarters))
origins <- seq.int(match("2017 Q2", quarters), n - horizon)
regime <- function(delta) ifelse(delta >= .5, "Rising", ifelse(delta <= -.5, "Falling", "Stable"))
regimes <- data.frame(Origin = quarters[origins],
  Trailing_4Q_pp = observed$Short[origins] - observed$Short[origins - 4L],
  Next_9Q_pp = observed$Short[origins + horizon] - observed$Short[origins])
regimes$Known_Regime <- regime(round(regimes$Trailing_4Q_pp, 6))
regimes$Realized_Regime <- regime(round(regimes$Next_9Q_pp, 6))
methods <- c("Anchored", "Flat", "Realized macro diagnostic")
macro_path <- function(o, method, macro_history = inputs$Macroeconomic) {
  future <- observed[rep(o, horizon), ]
  if (method == "Realized macro diagnostic") return(observed[o + seq_len(horizon), ])
  if (method == "Flat") return(future)
  # Reproduce the presentation candidate's projected Treasury shifts. The
  # observed credit and term spreads are constant unless a scenario is supplied.
  old <- observed$Short[seq.int(o - window + 1L, o)]
  fit_count <<- fit_count + 1L
  f <- stats::lm.fit(cbind(1, head(old, -1L)), tail(old, -1L))
  phi <- max(0, min(.85, f$coefficients[2L]))
  anchor <- mean(tail(old, 8L))
  new <- anchor + phi^seq_len(horizon) * (tail(old, 1L) - anchor)
  stopifnot(o <= nrow(macro_history))
  macro <- macro_history[o, , drop = FALSE]
  shifted <- function(name) pmax(0, macro[[name]] + new - tail(old, 1L))
  future$Short <- pmax(0, new)
  future$Spread <- shifted("BBB corporate yield") - shifted("10-year Treasury yield")
  future$Term <- shifted("10-year Treasury yield") - future$Short
  future
}
funding_specs <- list(Line = list(terms = c("Short", "Spread"), positive = TRUE),
  Signed = list(terms = c("Short", "VIX10"), positive = FALSE),
  Combined = list(terms = c("Short", "VIX10"), positive = TRUE),
  Deposits = list(terms = "Short", positive = TRUE),
  NetInterest = list(terms = c("Short", "Term"), positive = FALSE))
estimate_at_origin <- function(o) {
  rows <- seq.int(o - window + 1L, o)
  setNames(lapply(names(funding_specs), function(case) {
    s <- funding_specs[[case]]
    profile_fit(rate[[case]], observed[s$terms], rows, s$positive)
  }), names(funding_specs))
}
funding_paths <- function(o, fit, path) {
  amount <- function(case, exposure, floor_zero) {
    s <- funding_specs[[case]]
    project_rate(rate[[case]][o], fit[[case]], path[s$terms], floor_zero) *
      ending[[exposure]][o] / 400
  }
  # Scenario exposure is flat from the origin. Use a Treasury move from
  # observed repo cost, and the last observed subordinated debt expense.
  repo <- pmax(0, series$Repo[o] + (path$Short - observed$Short[o]) * ending$Repo[o] / 400)
  base <- repo + amount("Deposits", "Deposits", TRUE) + series$SubDebt[o]
  line <- amount("Line", "Wholesale", TRUE)
  signed <- amount("Signed", "Wholesale", FALSE)
  merged <- amount("Combined", "Wholesale", FALSE)
  data.frame(Line = line, Signed = signed, Merged = merged, TotalSeparate = base + line + signed,
             TotalMerged = base + merged, RateMarginNII = amount("NetInterest", "Assets", FALSE))
}
find_prior <- function(o, method, model) {
  match <- prior[prior$Origin == quarters[o] & prior$Macro_Method == method &
                   prior$Model == model, ]
  match <- match[order(match$Horizon), ]
  stopifnot(identical(match$Horizon, seq_len(horizon)),
            identical(match$Target_Quarter, quarters[o + seq_len(horizon)]))
  match
}
paths <- list()
funding_diagnostics <- list()
origin_repricing <- list()
for (o in origins) {
  fit <- estimate_at_origin(o)
  origin_repricing[[length(origin_repricing) + 1L]] <- data.frame(Origin = quarters[o],
    Line_Adjustment = 1 - fit$Line$phi, Line_Short_Beta = fit$Line$coefficients[["Short"]],
    Combined_Adjustment = 1 - fit$Combined$phi,
    Combined_Short_Beta = fit$Combined$coefficients[["Short"]])
  for (method in methods) {
    future_macro <- macro_path(o, method)
    forecast <- funding_paths(o, fit, future_macro)
    anchor <- find_prior(o, method, "Last observed PPNR")
    compact <- find_prior(o, method, "Direct NII AR")
    legacy <- find_prior(o, method, "Previous selected")
    targets <- c("II", "IE", "NIR", "NIE")
    build <- function(nii, ie, nir, nie) data.frame(II = nii + ie, IE = ie, NIR = nir, NIE = nie)
    keep <- function(z) setNames(z[paste0("Forecast_", targets)], targets)
    blend_nir <- (compact$Forecast_NIR + anchor$Forecast_NIR) / 2
    blend_nie <- (compact$Forecast_NIE + anchor$Forecast_NIE) / 2
    # Additional challengers isolate the net-interest equation and shrink
    # the non-interest changes toward the last observation by a fixed half.
    models <- list("Last observed PPNR" = keep(anchor),
      "Prior direct NII AR" = keep(compact),
      "Direct AR NII + half noninterest" = build(compact$Forecast_NII, forecast$TotalMerged, blend_nir, blend_nie),
      "Repeat NII + half noninterest" = build(anchor$Forecast_NII, forecast$TotalMerged, blend_nir, blend_nie),
      "Rate-responsive NII + half noninterest" = build(forecast$RateMarginNII, forecast$TotalMerged, blend_nir, blend_nie),
      "Previous gross one-factor" = keep(legacy),
      "Previous gross + separate funding" = build(legacy$Forecast_II - forecast$TotalSeparate,
        forecast$TotalSeparate, legacy$Forecast_NIR, legacy$Forecast_NIE),
      "Previous gross + merged funding" = build(legacy$Forecast_II - forecast$TotalMerged,
        forecast$TotalMerged, legacy$Forecast_NIR, legacy$Forecast_NIE))
    actual <- series[o + seq_len(horizon), targets]
    stopifnot(max(abs(as.matrix(actual) - as.matrix(anchor[paste0("Actual_", targets)]))) < 1e-9)
    actual$NII <- with(actual, II - IE)
    actual$PPNR <- with(actual, NII + NIR - NIE)
    names(actual) <- paste0("Actual_", names(actual))
    id <- data.frame(Origin = quarters[o], Macro_Method = method, Horizon = seq_len(horizon),
                     Target = quarters[o + seq_len(horizon)])
    paths[[length(paths) + 1L]] <- do.call(rbind, lapply(names(models), function(name) {
      z <- models[[name]]
      z$NII <- with(z, II - IE)
      z$PPNR <- with(z, NII + NIR - NIE)
      names(z) <- paste0("Forecast_", names(z))
      data.frame(id, Model = name, actual, z, row.names = NULL)
    }))
    actual_funding <- series[o + seq_len(horizon), c("TradingBorrowing", "SignedOther", "IE")]
    funding_diagnostics[[length(funding_diagnostics) + 1L]] <- data.frame(id,
      Actual_Line = actual_funding$TradingBorrowing, Actual_Signed = actual_funding$SignedOther,
      Actual_Combined = actual_funding$TradingBorrowing + actual_funding$SignedOther,
      Actual_IE = actual_funding$IE, Actual_Short = observed$Short[o + seq_len(horizon)],
      Forecast_Short = future_macro$Short, Last_Line = series$TradingBorrowing[o],
      Last_Signed = series$SignedOther[o], Last_IE = series$IE[o], One_Factor_IE = legacy$Forecast_IE,
      forecast)
  }
}
predictions <- do.call(rbind, paths)
funding <- do.call(rbind, funding_diagnostics)
stopifnot(all(is.finite(predictions$Forecast_PPNR)), all(predictions$Target %in% quarters),
          all(abs(predictions$Forecast_II - predictions$Forecast_IE - predictions$Forecast_NII) < 1e-9))
groups <- list("All 20" = quarters[origins])
for (column in c("Known_Regime", "Realized_Regime")) {
  for (label in c("Rising", "Falling", "Stable")) {
    groups[[paste(if (column == "Known_Regime") "At origin" else "Over horizon", label)]] <-
      regimes$Origin[regimes[[column]] == label]
  }
}
score_rows <- list()
for (group in names(groups)) {
  block <- predictions[predictions$Origin %in% groups[[group]], ]
  for (z in split(block, list(block$Model, block$Macro_Method), drop = TRUE)) {
    late <- z$Horizon >= 7L
    for (t in c("II", "IE", "NII", "NIR", "NIE", "PPNR")) {
      actual <- z[[paste0("Actual_", t)]]
      err <- abs(z[[paste0("Forecast_", t)]] - actual)
      mape <- if (t == "NII") rep(NA_real_, length(err)) else 100 * err / abs(actual)
      score_rows[[length(score_rows) + 1L]] <- data.frame(Group = group, Model = z$Model[1L],
        Macro_Method = z$Macro_Method[1L], Series = t, Origins = length(unique(z$Origin)),
        MAE = mean(err), MAPE = mean(mape), H7_9_MAE = mean(err[late]),
        H7_9_MAPE = mean(mape[late]))
    }
  }
}
scores <- do.call(rbind, score_rows)
funding_rows <- list()
for (group in c("All 20", "At origin Rising", "At origin Falling",
                "Over horizon Rising", "Over horizon Falling", "2019 Q4", "2022 Q1")) {
  keys <- if (group %in% names(groups)) groups[[group]] else group
  available <- funding[funding$Origin %in% keys, ]
  for (z in split(available, available$Macro_Method)) {
    errors <- with(z, data.frame(
      LineLast = Last_Line - Actual_Line, LineFitted = Line - Actual_Line,
      SignedLast = Last_Signed - Actual_Signed, SignedFitted = Signed - Actual_Signed,
      CombinedLast = Last_Line + Last_Signed - Actual_Combined,
      CombinedSeparate = Line + Signed - Actual_Combined, CombinedMerged = Merged - Actual_Combined,
      ShortRate_pp = Forecast_Short - Actual_Short,
      IELast = Last_IE - Actual_IE, IEOneFactor = One_Factor_IE - Actual_IE,
      IESeparate = TotalSeparate - Actual_IE, IEMerged = TotalMerged - Actual_IE))
    funding_rows[[length(funding_rows) + 1L]] <- data.frame(Group = group,
      Macro_Method = z$Macro_Method[1L], Origins = length(unique(z$Origin)), Forecast = names(errors),
      MAE = colMeans(abs(errors)), H7_9_MAE = colMeans(abs(errors[z$Horizon >= 7L, ])), row.names = NULL)
  }
}
funding_scores <- do.call(rbind, funding_rows)

# Apply the prescribed Fed path to the fitted funding equations, with the
# established flat bridge and exposures frozen at the last training quarter.
fed_dir <- file.path("results", "ppnr_fed_2025_severely_adverse")
scenario_files <- c("Severely adverse" = "fed_2025_severely_adverse_domestic.csv",
                    "Fed baseline" = "fed_2025_baseline_domestic.csv")
scenario_quarters <- c(paste("2025", paste0("Q", 1:4)), paste("2026", paste0("Q", 1:4)), "2027 Q1")
prior_scenarios <- read.csv(file.path(prior_dir, "fed_scenario_forecasts.csv"))
full_funding_fit <- estimate_at_origin(n)
pre_change_fit <- estimate_at_origin(match("2023 Q4", quarters))
run_scenario <- function(label) {
  scenario <- read.csv(file.path(fed_dir, scenario_files[[label]]), check.names = FALSE)
  i <- match(scenario_quarters, scenario$Date)
  stopifnot(!anyNA(i))
  macro <- rbind(observed[rep(n, 2L), ], features(scenario[i, ]))
  forecast <- funding_paths(n, full_funding_fit, macro)[-(1:2), ]
  pre_change <- funding_paths(n, pre_change_fit, macro)[-(1:2), ]
  old <- prior_scenarios[prior_scenarios$Model == "Previous selected" & prior_scenarios$Scenario == label, ]
  compact <- prior_scenarios[prior_scenarios$Model == "Direct NII AR" & prior_scenarios$Scenario == label, ]
  stopifnot(identical(old$Quarter, scenario_quarters), identical(compact$Quarter, scenario_quarters))
  half_nir <- (compact$NIR + series$NIR[n]) / 2
  half_nie <- (compact$NIE + series$NIE[n]) / 2
  data.frame(Scenario = label, Quarter = scenario_quarters, forecast,
    One_Factor_IE = old$IE, Pre2024_Merged_IE = pre_change$TotalMerged,
    One_Factor_PPNR = old$PPNR, Separate_PPNR = old$II - forecast$TotalSeparate + old$NIR - old$NIE,
    Merged_PPNR = old$II - forecast$TotalMerged + old$NIR - old$NIE,
    Pre2024_Merged_PPNR = old$II - pre_change$TotalMerged + old$NIR - old$NIE,
    Rate_Margin_II = forecast$RateMarginNII + forecast$TotalMerged,
    Half_NIR = half_nir, Half_NIE = half_nie,
    Rate_Margin_PPNR = forecast$RateMarginNII + half_nir - half_nie)
}
stress <- do.call(rbind, lapply(names(scenario_files), run_scenario))
stopifnot(all(is.finite(as.matrix(stress[setdiff(names(stress), c("Scenario", "Quarter"))]))),
          all(abs(with(stress, Rate_Margin_PPNR -
            (Rate_Margin_II - TotalMerged + Half_NIR - Half_NIE))) < 1e-9))

# A follow-up can reuse the verified estimates and paths without rewriting this run.
if (!isTRUE(get0("repricing_read_only", inherits = FALSE))) {
  dir.create(outdir, recursive = TRUE, showWarnings = FALSE)
  save_csv <- function(x, name) write.csv(x, file.path(outdir, paste0(name, ".csv")), row.names = FALSE)
  save_csv(repricing, "repricing_estimates")
  save_csv(drivers, "signed_expense_driver_tests")
  save_csv(cbind(Quarter = quarters, series, Wholesale = ending$Wholesale, Short = observed$Short,
                 Spread = observed$Spread, VIX = observed$VIX10 * 10), "quarterly_diagnostics")
  save_csv(regimes, "rate_regimes")
  save_csv(do.call(rbind, origin_repricing), "rolling_repricing")
  save_csv(predictions, "predictions")
  save_csv(scores, "model_scores")
  save_csv(funding, "funding_predictions")
  save_csv(funding_scores, "funding_scores")
  save_csv(stress, "stress_funding_paths")
  save_csv(data.frame(Training_End = tail(quarters, 1L), Origins = length(origins), Fits = fit_count), "run_summary")
}

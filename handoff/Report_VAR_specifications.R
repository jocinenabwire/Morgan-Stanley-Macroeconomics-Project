# Reproduce the selected W32 VAR fits and assess whether lagged total-asset
# growth adds predictive information. Run from the project root in RStudio.
# Estimation and rolling evaluation use training data only.

packages <- c("readr", "vars", "sandwich", "urca", "tseries")
missing_packages <- packages[!vapply(packages, requireNamespace, logical(1), quietly = TRUE)]
if (length(missing_packages)) stop("Missing R packages: ", paste(missing_packages, collapse = ", "))

output_dir <- file.path("results", "var_specifications_and_wald")
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
read_csv <- function(path, ...) readr::read_csv(path, show_col_types = FALSE, ...)
write_result <- function(data, filename) readr::write_csv(data, file.path(output_dir, filename))

training <- read_csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv")
dates <- as.Date(training$Date)
year <- as.integer(format(dates, "%Y"))
quarter <- (as.integer(format(dates, "%m")) - 1L) %/% 3L + 1L
quarters <- paste0(year, " Q", quarter)
stopifnot(length(quarters) == 62L, quarters[1] == "2009 Q1",
          tail(quarters, 1L) == "2024 Q2", all(diff(4L * year + quarter) == 1L))

align_quarters <- function(data, date_column) {
  stopifnot(!anyDuplicated(data[[date_column]]))
  rows <- match(quarters, data[[date_column]])
  stopifnot(!anyNA(rows))
  data[rows, ]
}
macro <- read_csv("2025-Table_1A_Historic_Domestic.csv")
macro <- align_quarters(macro[macro[["Scenario Name"]] == "Actual", ], "Date")
balance <- align_quarters(read_csv("Morgan_Stanley_Balance_Sheet.csv"), "Date")

levels <- data.frame(
  II = training[["Total interest income"]] / 1e6,
  IE = training[["Total interest expense"]] / 1e6,
  NIR = training[["Total noninterest income"]] / 1e6,
  NIE = training[["Total noninterest expense"]] / 1e6
)
aggregate_ppnr <- function(x) x[, "II"] - x[, "IE"] + x[, "NIR"] - x[, "NIE"]
levels$PPNR <- aggregate_ppnr(levels)
stopifnot(max(abs(levels$PPNR - training$PPNR / 1e6)) < 1e-8,
          all(levels$IE > 0), all(levels$NIE > 0), all(balance[["Total assets"]] > 0))

change <- function(x) c(NA_real_, diff(x))
data <- data.frame(
  d_II = change(levels$II),
  ddlog_IE = change(change(log(levels$IE))),
  d_NIR = change(levels$NIR),
  d_NIE = change(levels$NIE),
  g_NIE = change(log(levels$NIE)),
  d_Term_Spread = change(macro[["10-year Treasury yield"]] - macro[["3-month Treasury rate"]]),
  d_BBB_Spread = change(macro[["BBB corporate yield"]] - macro[["10-year Treasury yield"]]),
  d_Rate_10Y = change(macro[["10-year Treasury yield"]]),
  g_Total_Assets = 100 * change(log(balance[["Total assets"]]))
)

asset_growth <- data$g_Total_Assets[-1L]
adf <- urca::ur.df(asset_growth, type = "drift", lags = 4L, selectlags = "AIC")
kpss <- suppressWarnings(tseries::kpss.test(asset_growth, null = "Level"))
stationarity <- data.frame(N = length(asset_growth), Sample_Start = quarters[2L],
  Sample_End = tail(quarters, 1L), ADF_Statistic = adf@teststat[1L],
  ADF_5pct_Critical = adf@cval[1L, "5pct"], KPSS_Reported_P = kpss$p.value)
stopifnot(stationarity$ADF_Statistic < stationarity$ADF_5pct_Critical,
          stationarity$KPSS_Reported_P >= .05)
write_result(stationarity, "assets_stationarity.csv")

holdout_dir <- file.path("results", "ppnr_holdout_var_composite_20261120")
manifest <- read_csv(file.path(holdout_dir, "selected_model_manifest.csv"))
interest_dir <- file.path("results", "var_stationary_training_20261116")
noninterest_dir <- file.path("results", "var_noninterest_training_20261116")
rank1_ids <- c(II = "II_D__IE_G2__Base__VAR1",
               IE = "II_D__IE_G2__d_Rate_10Y__VAR2",
               NIR = "NIR_D__NIE_D__d_Rate_10Y__VAR3",
               NIE = "NIR_D__NIE_G__d_Rate_10Y__VAR3")
candidates <- lapply(c(interest_dir, noninterest_dir), function(directory) {
  read_csv(file.path(directory, "candidate_specifications.csv"))
})

model_spec <- function(id, purpose, pair) {
  catalog <- candidates[[match(pair, c("Interest", "Noninterest"))]]
  row <- catalog[catalog$Model_ID == id, ]
  stopifnot(nrow(row) == 1L)
  list(id = id, purpose = purpose, pair = pair, p = as.integer(row$P),
       variables = strsplit(row$Endogenous_Variables, " + ", fixed = TRUE)[[1L]])
}
holdout <- setNames(lapply(c("Interest", "Noninterest"), function(pair) {
  row <- manifest[manifest$Pair == pair, ]
  model_spec(row$Model_ID, "PPNR holdout baseline", pair)
}), c("Interest", "Noninterest"))
rank1 <- lapply(names(rank1_ids), function(target) {
  model_spec(rank1_ids[[target]], paste("Training rank 1 for", target),
             if (target %in% c("II", "IE")) "Interest" else "Noninterest")
})
augmented <- lapply(holdout, function(spec) {
  spec$id <- paste0(spec$id, "__Assets")
  spec$purpose <- "Balance sheet sensitivity"
  spec$variables <- c(spec$variables, "g_Total_Assets")
  spec
})
# The NIE rank 1 model also appears as the holdout non-interest VAR.
specs <- c(unname(holdout), rank1, unname(augmented))
unique_ids <- unique(vapply(specs, function(spec) spec$id, character(1)))
specs <- setNames(lapply(unique_ids, function(id) {
  matching <- Filter(function(spec) spec$id == id, specs)
  spec <- matching[[1L]]
  spec$purpose <- paste(vapply(matching, function(x) x$purpose, character(1)), collapse = " / ")
  spec
}), unique_ids)

window <- 32L
final_origin <- nrow(data)
fit_var <- function(spec, origin) {
  rows <- seq.int(origin - window + 1L, origin)
  input <- data[rows, spec$variables, drop = FALSE]
  stopifnot(all(is.finite(as.matrix(input))))
  vars::VAR(input, p = spec$p, type = "const")
}
max_root <- function(fit) max(Mod(vars::roots(fit)))
final_fits <- lapply(specs, fit_var, origin = final_origin)

spec_table <- do.call(rbind, lapply(specs, function(spec) {
  model <- final_fits[[spec$id]]
  root <- max_root(model)
  data.frame(Model_ID = spec$id, Role = spec$purpose, Pair = spec$pair,
             Endogenous_Variables = paste(spec$variables, collapse = " + "),
             Lag_Order = spec$p, Deterministic = "Constant", Window_Quarters = window,
             Window_Start = quarters[final_origin - window + 1L],
             Window_End = quarters[final_origin],
             First_Dependent_Quarter = quarters[final_origin - window + 1L + spec$p],
             Effective_N = model$obs, Residual_DF = df.residual(model$varresult[[1L]]),
             Max_Root = root, Stable = root < 1)
}))
for (spec in holdout) {
  row <- manifest[manifest$Model_ID == spec$id, ]
  stopifnot(nrow(row) == 1L, row$VAR_Lag_Order == spec$p,
            identical(strsplit(row$Endogenous_Variables, " + ", fixed = TRUE)[[1L]], spec$variables),
            abs(max_root(final_fits[[spec$id]]) - row$Final_Fit_Max_Root) < 1e-9)
}
write_result(spec_table, "model_specifications.csv")

coefficient_rows <- list()
fit_rows <- list()
for (id in names(final_fits)) {
  for (equation in names(final_fits[[id]]$varresult)) {
    model <- final_fits[[id]]$varresult[[equation]]
    details <- summary(model)
    coefficients <- details$coefficients
    coefficient_rows[[length(coefficient_rows) + 1L]] <- data.frame(
      Model_ID = id, Equation = equation, Term = rownames(coefficients),
      Estimate = coefficients[, 1], Std_Error = coefficients[, 2],
      t_Statistic = coefficients[, 3], P_Value = coefficients[, 4], row.names = NULL
    )
    fit_rows[[length(fit_rows) + 1L]] <- data.frame(
      Model_ID = id, Equation = equation, N = nobs(model), R2 = details$r.squared,
      Adjusted_R2 = details$adj.r.squared, Residual_DF = df.residual(model)
    )
  }
}
write_result(do.call(rbind, coefficient_rows), "coefficients.csv")
write_result(do.call(rbind, fit_rows), "equation_fit.csv")

equation_wald <- function(spec, outcome, predictor, test_group) {
  model <- final_fits[[spec$id]]$varresult[[outcome]]
  lag_terms <- paste0(predictor, ".l", seq_len(spec$p))
  coefficients <- coef(model)[lag_terms]
  stopifnot(all(is.finite(coefficients)))
  wald_f <- function(covariance) {
    as.numeric(crossprod(coefficients, solve(covariance[lag_terms, lag_terms], coefficients))) / spec$p
  }
  # Refit the same equation with a standard R intercept for HC3. vars uses
  # an explicit const column and edits the intercept attribute after fitting.
  predictors <- setdiff(names(coef(model)), "const")
  equation_data <- final_fits[[spec$id]]$datamat
  conventional <- lm(reformulate(predictors, response = outcome), data = equation_data)
  stopifnot(max(abs(fitted(conventional) - fitted(model))) < 1e-9)
  classic_f <- wald_f(vcov(model))
  hc3_f <- wald_f(sandwich::vcovHC(conventional, type = "HC3"))
  # Verify the classical Wald F by directly comparing the nested regressions.
  restricted <- lm(reformulate(setdiff(predictors, lag_terms), response = outcome),
                   data = equation_data)
  nested_f <- ((deviance(restricted) - deviance(model)) / spec$p) /
    (deviance(model) / df.residual(model))
  stopifnot(isTRUE(all.equal(nested_f, classic_f, tolerance = 1e-9)))
  data.frame(Group = test_group, Model_ID = spec$id, Equation = outcome,
    Tested_Predictor = predictor, Restrictions = paste(lag_terms, collapse = " + "),
    DF1 = spec$p, DF2 = df.residual(model), F = classic_f,
    P_Value = pf(classic_f, spec$p, df.residual(model), lower.tail = FALSE),
    HC3_F = hc3_f, HC3_P_Value = pf(hc3_f, spec$p, df.residual(model), lower.tail = FALSE))
}

wald <- do.call(rbind, lapply(names(holdout), function(pair) {
  baseline <- holdout[[pair]]
  with_assets <- augmented[[pair]]
  outcomes <- baseline$variables[1:2]
  rbind(
    equation_wald(baseline, outcomes[1], outcomes[2], "Baseline company cross-lags"),
    equation_wald(baseline, outcomes[2], outcomes[1], "Baseline company cross-lags"),
    equation_wald(with_assets, outcomes[1], "g_Total_Assets", "Balance sheet incremental"),
    equation_wald(with_assets, outcomes[2], "g_Total_Assets", "Balance sheet incremental")
  )
}))
wald$Holm_P_Value <- ave(wald$P_Value, wald$Group, FUN = function(x) p.adjust(x, "holm"))
wald$HC3_Holm_P_Value <- ave(wald$HC3_P_Value, wald$Group, FUN = function(x) p.adjust(x, "holm"))
write_result(wald, "wald_tests.csv")

# Compare recursive forecasts over the original 20 common origins.
# Future training outcomes only enter scoring, never fitting or forecasting.
horizon <- 9L
origins <- seq.int(match("2017 Q2", quarters), final_origin - horizon)
stopifnot(length(origins) == 20L, quarters[max(origins)] == "2022 Q1")

forecast_pair <- function(fit, spec, origin) {
  prediction <- predict(fit, n.ahead = horizon)$fcst
  series <- spec$variables[1:2]
  raw_names <- if (spec$pair == "Interest") c("II", "IE") else c("NIR", "NIE")
  predictions <- lapply(seq_along(series), function(j) {
    path <- prediction[[series[j]]][, "fcst"]
    history <- levels[[raw_names[j]]]
    anchor <- history[origin]
    switch(series[j],
      d_II = anchor + cumsum(path),
      d_NIR = anchor + cumsum(path),
      d_NIE = anchor + cumsum(path),
      g_NIE = exp(log(anchor) + cumsum(path)),
      ddlog_IE = {
        last_growth <- log(anchor) - log(history[origin - 1L])
        exp(log(anchor) + cumsum(last_growth + cumsum(path)))
      })
  })
  setNames(as.data.frame(predictions), raw_names)
}

variants <- list(
  "Baseline" = holdout,
  "Assets in interest only" = list(Interest = augmented$Interest, Noninterest = holdout$Noninterest),
  "Assets in non-interest only" = list(Interest = holdout$Interest, Noninterest = augmented$Noninterest),
  "Assets in both systems" = augmented
)
rolling <- do.call(rbind, lapply(names(variants), function(variant) {
  systems <- variants[[variant]]
  do.call(rbind, lapply(origins, function(origin) {
    interest <- fit_var(systems$Interest, origin)
    noninterest <- fit_var(systems$Noninterest, origin)
    paths <- cbind(forecast_pair(interest, systems$Interest, origin),
                   forecast_pair(noninterest, systems$Noninterest, origin))
    paths$PPNR <- aggregate_ppnr(paths)
    do.call(rbind, lapply(names(paths), function(target) {
      data.frame(Variant = variant, Origin = quarters[origin],
                 Target_Quarter = quarters[origin + seq_len(horizon)], Horizon = seq_len(horizon),
                 Target = target, Actual_USD_bn = levels[[target]][origin + seq_len(horizon)],
                 Forecast_USD_bn = paths[[target]], Interest_Root = max_root(interest),
                 Noninterest_Root = max_root(noninterest))
    }))
  }))
}))
stopifnot(nrow(rolling) == length(variants) * length(origins) * horizon * 5L,
          all(is.finite(rolling$Forecast_USD_bn)), all(rolling$Actual_USD_bn != 0))
# Check that the original training forecasts are reproduced for all four components.
for (pair in names(holdout)) {
  directory <- if (pair == "Interest") interest_dir else noninterest_dir
  previous <- read_csv(file.path(directory, "all_origin_forecasts.csv"))
  previous <- previous[previous$Model_ID == holdout[[pair]]$id, ]
  for (target in if (pair == "Interest") c("II", "IE") else c("NIR", "NIE")) {
    saved <- previous[previous$Target == target, ]
    recreated <- rolling[rolling$Variant == "Baseline" & rolling$Target == target, ]
    aligned <- match(paste(recreated$Origin, recreated$Horizon),
                     paste(saved$Origin_Quarter, saved$Horizon))
    stopifnot(!anyNA(aligned), max(abs(recreated$Forecast_USD_bn -
                                       saved$Forecast_Billions[aligned])) < 1e-8)
  }
}
write_result(rolling, "training_rolling_forecasts.csv")
rolling$Error_USD_bn <- rolling$Forecast_USD_bn - rolling$Actual_USD_bn
rolling$APE <- 100 * abs(rolling$Error_USD_bn / rolling$Actual_USD_bn)
score <- function(x) {
  data.frame(Variant = x$Variant[1], Target = x$Target[1], Observations = nrow(x),
             MAPE_pct = mean(x$APE), MAE_USD_bn = mean(abs(x$Error_USD_bn)),
             RMSE_USD_bn = sqrt(mean(x$Error_USD_bn^2)))
}
scores <- do.call(rbind, lapply(split(rolling, list(rolling$Variant, rolling$Target)), score))
write_result(scores, "training_rolling_scores.csv")

# Secondary comparison on the same origins for all variants, omitting any
# origin where either augmented system was unstable.
all_augmented <- rolling[rolling$Variant == "Assets in both systems", ]
stable_origins <- unique(all_augmented$Origin[all_augmented$Interest_Root < 1 &
                                              all_augmented$Noninterest_Root < 1])
stable_rolling <- rolling[rolling$Origin %in% stable_origins, ]
stable_scores <- do.call(rbind, lapply(
  split(stable_rolling, list(stable_rolling$Variant, stable_rolling$Target)), score
))
write_result(stable_scores, "training_rolling_scores_common_stable.csv")
stability <- unique(rolling[c("Variant", "Origin", "Interest_Root", "Noninterest_Root")])
write_result(stability, "training_rolling_stability.csv")
cat("Saved the VAR specifications, inference and training forecast comparisons to ", output_dir, "\n", sep = "")


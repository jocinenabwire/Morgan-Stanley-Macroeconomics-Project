# Training-only test of constant quarterly stock-market and CRE-index growth.
# Run from the project root. Keep the interest forecasts and the OLS terms fixed.
source("OLS_origin_predictors.R")
window <- 32L
horizon <- 9L
train <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv", check.names = FALSE)
date <- as.Date(train$Date)
quarter <- paste0(format(date, "%Y"), " Q", (as.integer(format(date, "%m")) - 1L) %/% 3L + 1L)
stopifnot(tail(quarter, 1L) == "2024 Q2")
bank <- data.frame(Revenue = train[["Total noninterest income"]] / 1e6,
                   Expense = train[["Total noninterest expense"]] / 1e6)

stock <- "Dow Jones Total Stock Market Index (Level)"
cre <- "Commercial Real Estate Price Index (Level)"
macro <- read.csv("2025-Table_1A_Historic_Domestic.csv", nrows = 194L, check.names = FALSE)
stopifnot(tail(macro$Date, 1L) == "2024 Q2", all(macro[["Scenario Name"]] == "Actual"))
macro_rows <- match(quarter, macro$Date)
stopifnot(!anyNA(macro_rows))
forecast_file <- "results/ppnr_rate_regime_training/forecasts.csv"
saved <- read.csv(forecast_file)
origin_names <- unique(saved$Origin[saved$Lead == horizon])
stopifnot(length(origin_names) == 20L, origin_names[1] == "2017 Q2",
          tail(origin_names, 1L) == "2022 Q1")
reference <- function(name) {
  d <- subset(saved, Model == name & Origin %in% origin_names)
  d <- d[order(d$Origin, d$Lead), ]
  stopifnot(identical(d$Origin, rep(origin_names, each = horizon)),
            identical(d$Lead, rep(seq_len(horizon), length(origin_names))),
            all(d$Target <= "2024 Q2"))
  d
}
direct <- reference("Direct NII macro + compact")
repeat_last <- reference("Repeat last PPNR")
stopifnot(identical(direct$Target, repeat_last$Target))

# Refit the two original compact equations at each origin. Only the
# assumptions for the future market driver change in this experiment.
lag1 <- function(x) c(NA_real_, head(x, -1L))
fit_component <- function(y, x, origin) {
  dy <- ppnr_transform_predictor(y, "Difference")
  rows <- seq.int(origin - window + 1L, origin)
  fit <- lm.fit(cbind(Intercept = 1, Market = x[rows], Lag = lag1(dy)[rows]), dy[rows])
  stopifnot(fit$rank == 3L, all(is.finite(fit$coefficients)), abs(fit$coefficients[["Lag"]]) < 1)
  list(Coefficients = fit$coefficients, Level = y[origin], Change = dy[origin])
}
project_component <- function(model, market) {
  b <- model$Coefficients
  previous_change <- model$Change
  path_changes <- numeric(horizon)
  for (h in seq_len(horizon)) {
    previous_change <- b[["Intercept"]] + b[["Market"]] * market[h] + b[["Lag"]] * previous_change
    path_changes[h] <- previous_change
  }
  model$Level + cumsum(path_changes)
}
origins <- match(origin_names, quarter)
stock_change <- ppnr_transform_predictor(macro[[stock]], "LogGrowth")[macro_rows]
cre_change <- ppnr_transform_predictor(macro[[cre]], "Difference")[macro_rows]
revenue_fit <- lapply(origins, function(o) fit_component(bank$Revenue, stock_change, o))
expense_fit <- lapply(origins, function(o) fit_component(bank$Expense, cre_change, o))
origin_paths <- function(i, stock_rate, cre_rate) {
  # Input rates are percentages per quarter. The stock regressor is a log
  # return, and the CRE regressor is an index-point difference.
  stock_driver <- rep(100 * log1p(stock_rate / 100), horizon)
  cre_level <- macro[[cre]][macro_rows[origins[i]]] * (1 + cre_rate / 100)^(0:horizon)
  cbind(Revenue = project_component(revenue_fit[[i]], stock_driver),
        Expense = project_component(expense_fit[[i]], diff(cre_level)))
}
all_paths <- function(stock_rates, cre_rates) {
  do.call(rbind, lapply(seq_along(origins), function(i) origin_paths(i, stock_rates[i], cre_rates[i])))
}
flat <- all_paths(rep(0, length(origins)), rep(0, length(origins)))
stopifnot(max(abs(flat[, "Revenue"] - direct$Forecast_NIR)) < 1e-8,
          max(abs(flat[, "Expense"] - direct$Forecast_NIE)) < 1e-8,
          max(abs(rowSums(cbind(direct$Forecast_NII, flat[, "Revenue"], -flat[, "Expense"])) -
                    direct$Forecast_PPNR)) < 1e-8)

# A geometric average compounds to the same total change as the observed
# index. Use all available history, or only twenty years, through each origin.
geometric_rate <- function(x) {
  x <- x[is.finite(x)]
  100 * expm1((log(tail(x, 1L)) - log(x[1L])) / (length(x) - 1L))
}
historic_rates <- function(driver, observations) {
  vapply(macro_rows[origins], function(i) {
    geometric_rate(tail(macro[[driver]][seq_len(i)], observations))
  }, numeric(1))
}
average_rates <- cbind(Stock = historic_rates(stock, nrow(macro)), CRE = historic_rates(cre, nrow(macro)))
recent_rates <- cbind(Stock = historic_rates(stock, 81L), CRE = historic_rates(cre, 81L))

stock_grid <- seq(-5, 5, by = .125)
cre_grid <- seq(-3, 3, by = .125)
grid <- expand.grid(Stock = stock_grid, CRE = cre_grid)
stock_paths <- sapply(stock_grid, function(s) all_paths(rep(s, length(origins)), rep(0, length(origins)))[, "Revenue"])
cre_paths <- sapply(cre_grid, function(c) all_paths(rep(0, length(origins)), rep(c, length(origins)))[, "Expense"])
stock_cols <- match(grid$Stock, stock_grid)
cre_cols <- match(grid$CRE, cre_grid)
keep_rows <- function(indices) which(direct$Origin %in% origin_names[indices])
mape <- function(pred, actual) 100 * mean(abs(pred / actual - 1))
choose_rates <- function(indices, objective, positive_only = FALSE) {
  rows <- keep_rows(indices)
  allowed <- which(!positive_only | (grid$Stock >= 0 & grid$CRE >= 0))
  if (objective == "components") {
    s <- apply(stock_paths[rows, , drop = FALSE], 2L, mape, actual = direct$Actual_NIR[rows])
    c <- apply(cre_paths[rows, , drop = FALSE], 2L, mape, actual = direct$Actual_NIE[rows])
    score <- s[stock_cols[allowed]] + c[cre_cols[allowed]]
  } else {
    revenue <- stock_paths[rows, stock_cols[allowed], drop = FALSE]
    expense <- cre_paths[rows, cre_cols[allowed], drop = FALSE]
    actual <- direct$Actual_PPNR[rows]
    score <- 100 * colMeans(abs((revenue - expense + direct$Forecast_NII[rows]) / actual - 1))
  }
  index <- allowed[order(score, abs(grid$Stock[allowed]) + abs(grid$CRE[allowed]))[1L]]
  unlist(grid[index, ], use.names = TRUE)
}

n <- length(origins)
late <- which(origin_names >= "2020 Q3")
early <- seq_len(5L)
stopifnot(all(origins[early] + horizon <= origins[min(late)]))
repeat_rates <- function(rates) matrix(rep(rates, each = n), ncol = 2L, dimnames = list(NULL, names(rates)))
walk <- function(objective, positive_only = FALSE) {
  rates <- matrix(NA_real_, nrow = n, ncol = 2L, dimnames = list(NULL, names(grid)))
  for (i in late) {
    completed <- which(origins + horizon <= origins[i])
    stopifnot(length(completed) >= length(early))
    rates[i, ] <- choose_rates(completed, objective, positive_only)
  }
  rates
}
methods <- list(
  "Flat indices" = repeat_rates(c(Stock = 0, CRE = 0)),
  "Expanding historical growth" = average_rates,
  "Historical stock growth only" = cbind(Stock = average_rates[, "Stock"], CRE = 0),
  "Historical CRE growth only" = cbind(Stock = 0, CRE = average_rates[, "CRE"]),
  "Trailing 20-year growth" = recent_rates,
  "Early fixed, minimize component MAPEs" = repeat_rates(choose_rates(early, "components")),
  "Early fixed, minimize PPNR MAPE" = repeat_rates(choose_rates(early, "PPNR")),
  "Early fixed, nonnegative PPNR rates" = repeat_rates(choose_rates(early, "PPNR", TRUE)),
  "Walk-forward, minimize component MAPEs" = walk("components"),
  "Walk-forward, minimize PPNR MAPE" = walk("PPNR"),
  "Walk-forward, nonnegative PPNR rates" = walk("PPNR", TRUE),
  "Retrospective all 20, minimize component MAPEs" = repeat_rates(choose_rates(seq_len(n), "components")),
  "Retrospective all 20, minimize PPNR MAPE" = repeat_rates(choose_rates(seq_len(n), "PPNR")),
  "Retrospective all 20, nonnegative PPNR rates" = repeat_rates(choose_rates(seq_len(n), "PPNR", TRUE)),
  "Retrospective late seven, minimize component MAPEs" = repeat_rates(choose_rates(late, "components")),
  "Retrospective late seven, minimize PPNR MAPE" = repeat_rates(choose_rates(late, "PPNR")),
  "Retrospective late seven, nonnegative PPNR rates" = repeat_rates(choose_rates(late, "PPNR", TRUE))
)
scopes <- list("All 20 origins" = seq_len(n), "Early five origins" = early, "Later seven origins" = late)
score_path <- function(pred, scope, leads, interest) {
  rows <- keep_rows(scope)
  rows <- intersect(rows, which(direct$Lead %in% leads))
  stopifnot(all(is.finite(pred[rows, ])))
  nir <- pred[rows, "Revenue"]
  nie <- pred[rows, "Expense"]
  actual_net <- direct$Actual_NIR[rows] - direct$Actual_NIE[rows]
  c(Origins = length(scope), Forecast_Errors = length(rows),
    Revenue_MAPE = mape(nir, direct$Actual_NIR[rows]),
    Expense_MAPE = mape(nie, direct$Actual_NIE[rows]),
    Revenue_Bias_USD_bn = mean(nir - direct$Actual_NIR[rows]),
    Expense_Bias_USD_bn = mean(nie - direct$Actual_NIE[rows]),
    Net_Noninterest_MAPE = mape(nir - nie, actual_net),
    Net_Noninterest_MAE_USD_bn = mean(abs(nir - nie - actual_net)),
    PPNR_MAPE = mape(nir - nie + interest[rows], direct$Actual_PPNR[rows]))
}
methods_paths <- lapply(methods, function(rates) all_paths(rates[, "Stock"], rates[, "CRE"]))
methods_paths[["Repeat all components"]] <- cbind(Revenue = repeat_last$Forecast_NIR,
                                                  Expense = repeat_last$Forecast_NIE)
scores <- do.call(rbind, lapply(names(scopes), function(s) {
  do.call(rbind, lapply(names(methods_paths), function(k) {
    scope <- scopes[[s]]
    if (startsWith(k, "Walk-forward") && s != "Later seven origins") return(NULL)
    pred <- methods_paths[[k]]
    do.call(rbind, lapply(c("Direct net interest", "Repeat net interest"), function(i) {
      if (k == "Repeat all components" && i != "Repeat net interest") return(NULL)
      rate <- if (i == "Direct net interest") direct$Forecast_NII else repeat_last$Forecast_NII
      do.call(rbind, lapply(c("1–9", "7–9", as.character(seq_len(horizon))), function(h) {
        leads <- switch(h, "1–9" = seq_len(horizon), "7–9" = 7:9, as.integer(h))
        data.frame(Scope = s, Method = k, Interest = i, Horizons = h,
                   as.list(score_path(pred, scope, leads, rate)))
      }))
    }))
  }))
}))
by_origin <- do.call(rbind, lapply(names(methods), function(k) {
  data.frame(Method = k, Origin = origin_names,
             Eligible_Completed_Origins = vapply(origins, function(o) sum(origins + horizon <= o), integer(1)),
             Stock_Growth_pct = methods[[k]][, "Stock"], CRE_Growth_pct = methods[[k]][, "CRE"])
}))
out <- file.path("results", "ppnr_noninterest_index_growth")
dir.create(out, recursive = TRUE, showWarnings = FALSE)
write.csv(scores, file.path(out, "scores.csv"), row.names = FALSE)
write.csv(by_origin, file.path(out, "rates_by_origin.csv"), row.names = FALSE)
print(subset(scores, Scope == "Later seven origins" & Horizons == "1–9" &
               (Interest == "Direct net interest" | Method == "Repeat all components")),
      row.names = FALSE, digits = 4)

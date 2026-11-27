# Test whether cyclical predictors add value to the existing non-interest models.
# Run from the project root. Read training outcomes and precomputed one-sided gaps.
source("OLS_origin_predictors.R")
window <- 32L
horizon <- 9L
out <- file.path("results", "ppnr_noninterest_cycle_combinations_training")
gap_dir <- file.path("results", "ppnr_component_output_gaps_training")
train <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv", check.names = FALSE)
date <- as.Date(train$Date)
quarter <- function(d) paste(format(d, "%Y"), paste0("Q", (as.integer(format(d, "%m")) - 1L) %/% 3L + 1L))
q <- quarter(date)
stopifnot(length(q) == 62L, tail(q, 1L) == "2024 Q2")
inputs <- read_ppnr_origin_sources(q)
y <- data.frame(NIR = train[["Total noninterest income"]] / 1e6,
                NIE = train[["Total noninterest expense"]] / 1e6)
raw <- read.csv("y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv", nrows = length(q))
stopifnot(identical(raw$ReportDate, train$Date), all(raw$RSSD_ID == 2162966))
change <- function(x) c(NA_real_, diff(x))
lag1 <- function(x) c(NA_real_, head(x, -1L))
y$COMP <- change(raw$BHCK4135)
y$COMP[endsWith(q, "Q1")] <- raw$BHCK4135[endsWith(q, "Q1")]
y$COMP <- y$COMP / 1e6
stopifnot(all(y$COMP > 0), all(y$NIE > y$COMP))
g <- read.csv(file.path(gap_dir, "indicators.csv"), check.names = FALSE)
stopifnot(identical(g$Quarter, q))
credit <- read.csv("data_splits/training_macro/cycle_indicators/NFCICREDIT.csv")
stopifnot(max(credit$observation_date) <= "2024-06-30")
credit <- with(credit, tapply(NFCICREDIT, quarter(as.Date(observation_date)), mean))
drivers <- data.frame(
  GDP_trend = g[["GDP gap vs 2% trend"]],
  GDP_HP = g[["GDP gap, one-sided HP"]],
  GDP_growth = g[["GDP growth less 2%"]],
  Credit_gap = g[["Bank-loan gap, one-sided HP"]],
  Credit_tightness = unname(credit[q]),
  Payroll_gap = g[["Payroll gap, one-sided HP"]],
  Vacancies = g[["Log vacancies per unemployed"]],
  Wage_growth = g[["Financial wage growth"]],
  Wage_gap = g[["Financial wage growth gap"]])
stopifnot(all(is.finite(as.matrix(drivers))))
feature_groups <- c(GDP_trend = "GDP", GDP_HP = "GDP", GDP_growth = "GDP",
                    Credit_gap = "Credit", Credit_tightness = "Credit",
                    Payroll_gap = "Labor", Vacancies = "Labor",
                    Wage_growth = "Wages", Wage_gap = "Wages")
base_driver <- data.frame(
  NIR = ppnr_transform_predictor(inputs$Macroeconomic[["Dow Jones Total Stock Market Index (Level)"]], "LogGrowth"),
  NIE = change(inputs$Macroeconomic[["Commercial Real Estate Price Index (Level)"]]))

read_training <- function(path, model) {
  x <- read.csv(file.path("results", path))
  z <- x[x$Origin <= "2022 Q1", ]
  if (!is.null(model)) z <- z[z$Model == model, ]
  stopifnot(all(z$Target <= "2024 Q2"))
  z
}
main <- read_training("ppnr_rate_regime_training/forecasts.csv", "Direct NII macro + compact")
origins <- match(unique(main$Origin), q)
keys <- function(x) paste(x$Origin, x$Target, x$Lead)
aligned <- function(z) {
  stopifnot(identical(keys(z), keys(main)))
  z
}
stopifnot(nrow(main) == 180L, length(origins) == 20L, all(table(main$Origin) == horizon),
          max(origins) + horizon == length(q))
repeat_last <- aligned(read_training("ppnr_rate_regime_training/forecasts.csv", "Repeat last PPNR"))
legacy_var <- aligned(read_training("ppnr_rate_regime_training/forecasts.csv", "Legacy VAR"))
blend <- aligned(read_training("ppnr_net_interest_repair/forecasts_and_component_errors.csv",
                               "Repeat NII + blend NIR with 8Q average"))
split <- read.csv("results/ppnr_vintage_rates_noninterest/noninterest_component_predictions.csv")
split <- subset(split, Method == "Projected market" & Origin <= "2022 Q1")
split$Lead <- split$Horizon
split <- aligned(split)
earlier <- read.csv(file.path(gap_dir, "forecasts.csv"))
comp_previous <- aligned(subset(earlier, Component == "NIE built from compensation" &
                    Model == "Financial wage growth + payroll gap | AR2 path"))
stopifnot(max(abs(split$Actual_Compensation - y$COMP[match(main$Target, q)])) < 1e-8)

# A specification uses up to one signal from each group. The compensation
# specifications include a wage or labor signal. This avoids treating two
# transforms of the same series as independent sources of information.
subsets <- c(list(character()), unlist(lapply(1:3, function(k)
  combn(names(drivers), k, simplify = FALSE)), recursive = FALSE))
subsets <- Filter(function(x) !anyDuplicated(feature_groups[x]), subsets)
expense_combos <- Filter(function(x) !length(x) || any(feature_groups[x] %in% c("Labor", "Wages")), subsets)
macro_lag <- as.data.frame(lapply(drivers, lag1))
fits <- 0L
fit <- function(x, y) {
  if (any(!is.finite(x)) || any(!is.finite(y))) stop("Bad estimation input.")
  fits <<- fits + 1L
  m <- lm.fit(x, y)
  if (m$rank != ncol(x) || any(!is.finite(m$coefficients))) return(NULL)
  m$coefficients
}
project <- function(history, p) {
  x <- tail(history, window)
  center <- mean(x)
  z <- embed(x - center, p + 1L)
  b <- fit(z[, -1L, drop = FALSE], z[, 1L])
  if (is.null(b)) return(rep(tail(x, 1L), horizon))
  if (p == 1L) b <- max(-.93, min(.93, b))
  if (p == 2L && any(Mod(polyroot(c(1, -b))) <= 1 / .97)) return(project(history, 1L))
  state <- rev(tail(x - center, p))
  forecasts <- numeric(horizon)
  for (h in seq_len(horizon)) {
    forecasts[h] <- sum(state * b)
    state <- head(c(forecasts[h], state), p)
  }
  center + forecasts
}
project_changes <- function(history, b, x, convert, lag_name = "Lag") {
  if (is.null(b) || abs(b[[lag_name]]) >= 1) return(rep(NA_real_, horizon))
  prior <- tail(change(history), 1L)
  d <- numeric(horizon)
  fx <- as.vector(x %*% b[colnames(x)])
  for (h in seq_len(horizon)) {
    prior <- fx[h] + b[[lag_name]] * prior
    d[h] <- prior
  }
  convert(tail(history, 1L) + cumsum(d))
}
model_name <- function(block, cols, driver_path, shrink) {
  signal <- if (length(cols)) paste(cols, collapse = " + ") else "No cycle"
  paste(block, signal, driver_path, paste0(shrink * 100, "% adjustment"), sep = " | ")
}

run_origin <- function(o) {
  rows <- seq.int(o - window + 1L, o)
  history <- seq_len(o)
  known <- drivers[seq_len(o - 1L), , drop = FALSE]
  projected <- list(AR1 = as.data.frame(lapply(known, project, p = 1L)),
                    AR2 = as.data.frame(lapply(known, project, p = 2L)),
                    Flat = known[rep(nrow(known), horizon), , drop = FALSE])
  observed_lag <- macro_lag[rows, , drop = FALSE]
  anchor_lag <- colMeans(tail(known, 4L))
  old <- subset(split, Origin == q[o])
  stopifnot(nrow(old) == horizon)
  start <- tail(history, 4L)
  result <- list(NIR = list(), NIE = list(), COMP = list())
  for (component in c("NIR", "NIE")) {
    observed <- y[[component]][history]
    d <- change(observed)
    baseline_x <- cbind(Intercept = 1, Market = base_driver[[component]][rows], Lag = lag1(d)[rows])
    baseline_f <- cbind(Intercept = rep(1, horizon), Market = 0)
    baseline_fit <- fit(baseline_x, d[rows])
    baseline <- project_changes(observed, baseline_fit, baseline_f, identity)
    reference <- main[[paste0("Forecast_", component)]][main$Origin == q[o]]
    stopifnot(max(abs(baseline - reference)) < 1e-8)
    make_block <- function(forecast) {
      if (component == "NIR") (forecast + mean(tail(observed, 8L))) / 2 else forecast
    }
    baseline <- make_block(baseline)
    if (component == "NIR") {
      reference_blend <- blend$Forecast_NIR[blend$Origin == q[o]]
      stopifnot(max(abs(baseline - reference_blend)) < 1e-8)
    }
    result[[component]][[model_name("Augment compact", character(), "None", 1)]] <- baseline
    for (cols in subsets[lengths(subsets) > 0]) {
      b <- fit(cbind(baseline_x, as.matrix(observed_lag[, cols, drop = FALSE])), d[rows])
      for (method in names(projected)) {
        future_x <- cbind(baseline_f, as.matrix(projected[[method]][, cols, drop = FALSE]))
        candidate <- make_block(project_changes(observed, b, future_x, identity))
        for (weight in c(.5, 1)) {
          result[[component]][[model_name("Augment compact", cols, method, weight)]] <-
            baseline + weight * (candidate - baseline)
        }
      }
    }
  }
  # Isolate the compensation equation. Retain the original split model's
  # revenue path and other expense. Fit changes jointly on revenue and
  # the lagged indicators, then anchor the level to recent observations.
  comp_history <- y$COMP[history]
  nir_history <- y$NIR[history]
  comp_change <- change(comp_history)
  rev_fit <- cbind(Intercept = 1, Revenue = change(nir_history)[rows])
  revenue_deviation <- old$NIR - mean(nir_history[start])
  comp_anchor <- mean(comp_history[start])
  base_comp <- comp_anchor + pmin(1, pmax(0, fit(rev_fit, comp_change[rows])["Revenue"])) * revenue_deviation
  stopifnot(max(abs(base_comp - old$Compensation)) < 1e-8)
  for (cols in expense_combos[lengths(expense_combos) > 0]) {
    b <- fit(cbind(rev_fit, as.matrix(observed_lag[, cols, drop = FALSE]) -
                  as.matrix(drivers[rows - 2L, cols, drop = FALSE])),
             comp_change[rows])
    if (is.null(b)) next
    revenue_fit <- pmin(1, pmax(0, b["Revenue"]))
    # Integrate the fitted change from the same recent anchor as revenue.
    for (method in names(projected)) {
      x <- as.matrix(projected[[method]][, cols, drop = FALSE])
      gap <- sweep(x, 2, anchor_lag[cols], "-")
      comp <- comp_anchor + revenue_fit * revenue_deviation + as.vector(gap %*% b[cols])
      for (weight in c(.5, 1)) {
        label <- model_name("Augment revenue-linked comp", cols, method, weight)
        candidate <- base_comp + weight * (comp - base_comp)
        result$COMP[[label]] <- candidate
        result$NIE[[label]] <- candidate + old$Other_Cost
      }
    }
  }
  result
}
forecasts <- lapply(origins, run_origin)
models <- lapply(c("NIR","NIE","COMP"), function(component) {
  z <- lapply(forecasts, "[[", component)
  keep <- Reduce(intersect, lapply(z, names))
  ans <- setNames(lapply(keep, function(name) unlist(lapply(z, "[[", name), use.names = FALSE)), keep)
  Filter(function(x) length(x) == nrow(main) && all(is.finite(x) & x > 0), ans)
})
names(models) <- c("NIR","NIE","COMP")
for (component in c("NIR","NIE")) {
  models[[component]][["Repeat last"]] <- repeat_last[[paste0("Forecast_", component)]]
  models[[component]][["Legacy VAR"]] <- legacy_var[[paste0("Forecast_", component)]]
  models[[component]][["Compact OLS"]] <- main[[paste0("Forecast_", component)]]
}
models$NIR[["Eight-quarter revenue blend"]] <- blend$Forecast_NIR
models$NIR[["Augment compact | No cycle | None | 100% adjustment"]] <- NULL
models$NIE[["Augment compact | No cycle | None | 100% adjustment"]] <- NULL
models$NIE[["Previous wage + payroll compensation"]] <- comp_previous$Forecast
models$NIE[["Existing split expense"]] <- split$NIE
models$COMP[["Existing revenue-linked compensation"]] <- split$Compensation
stopifnot(all(vapply(models, length, integer(1)) > 0))

scores <- do.call(rbind, lapply(names(models), function(component) {
  actual <- y[[component]][match(main$Target, q)]
  do.call(rbind, lapply(names(models[[component]]), function(model) {
    err <- models[[component]][[model]] - actual
    data.frame(Component = component, Model = model, Origin = main$Origin, Target = main$Target,
               Lead = main$Lead, APE = 100 * abs(err / actual), AE_USD_bn = abs(err))
  }))
}))
early <- q[head(origins, 5L)]
late <- q[tail(origins, 7L)]
stopifnot(origins[5L] + horizon <= origins[14L], all(scores$Target <= "2024 Q2"))
aggregate_scores <- function(s, weights = rep(1, nrow(s))) {
  measures <- s[c("APE","AE_USD_bn")] * weights
  id <- s[c("Component","Model")]
  grouped <- aggregate(measures, id, sum)
  divisor <- aggregate(weights, id, sum)$x
  setNames(data.frame(grouped[1:2], grouped[3:4] / divisor), c("Component","Model","MAPE","MAE_USD_bn"))
}
scopes <- list("All 20" = scores,
               "All 20, late 2x" = scores,
               "Early five" = subset(scores, Origin %in% early),
               "Later seven" = subset(scores, Origin %in% late),
               "Later seven Q7–9" = subset(scores, Origin %in% late & Lead >= 7L))
summary <- do.call(rbind, lapply(names(scopes), function(name) {
  z <- scopes[[name]]
  weights <- if (name == "All 20, late 2x") 1L + (z$Origin %in% late) else rep(1, nrow(z))
  data.frame(Scope = name, aggregate_scores(z, weights), row.names = NULL)
}))
is_challenger <- function(name) startsWith(name, "Augment")
select_model <- function(table, component) {
  z <- table[table$Component == component & is_challenger(table$Model), ]
  z$Model[order(z$MAPE, z$MAE_USD_bn)[1L]]
}
winners <- do.call(rbind, lapply(names(scopes)[1:3], function(s) {
  group <- summary[summary$Scope == s, ]
  do.call(rbind, lapply(names(models), function(c) {
    chosen <- select_model(group, c)
    data.frame(Selection = s, subset(summary, Component == c & Model == chosen), row.names = NULL)
  }))
}))
# At each of the later origins, select only on completed previous paths.
# Prior observed outcomes are cut by target date, never by forecast origin alone.
benchmark_names <- c(NIR = "Eight-quarter revenue blend", NIE = "Legacy VAR",
                     COMP = "Existing revenue-linked compensation")
rolling <- do.call(rbind, lapply(late, function(o) {
  eligible <- unique(main$Origin[main$Lead == horizon & main$Target <= o])
  stopifnot(length(eligible) >= 5L)
  comparison <- aggregate_scores(subset(scores, Origin %in% eligible))
  do.call(rbind, lapply(names(models), function(c) {
    m <- select_model(comparison, c)
    challenger <- subset(comparison, Component == c & Model == m)
    reference <- subset(comparison, Component == c & Model == benchmark_names[[c]])
    stopifnot(nrow(challenger) == 1L, nrow(reference) == 1L)
    guarded <- if (challenger$MAPE < reference$MAPE && challenger$MAE_USD_bn < reference$MAE_USD_bn)
      m else reference$Model
    picks <- c("Select challenger" = m, "Require improvement vs benchmark" = guarded)
    do.call(rbind, lapply(names(picks), function(rule) {
      choice <- picks[[rule]]
      data.frame(Rule = rule, Choice = choice, Prior_Complete_Paths = length(eligible),
        subset(scores, Origin == o & Component == c & Model == choice)[c("Component","Origin","Target","Lead","APE","AE_USD_bn")])
    }))
  }))
}))
rolling_for_summary <- transform(rolling, Model = Rule)
rolling_summary <- rbind(data.frame(Scope = "Later seven", aggregate_scores(rolling_for_summary)),
                         data.frame(Scope = "Later seven Q7–9", aggregate_scores(subset(rolling_for_summary, Lead >= 7L))))
dir.create(out, recursive = TRUE, showWarnings = FALSE)
write.csv(summary, file.path(out, "component_scores.csv"), row.names = FALSE)
write.csv(winners, file.path(out, "selected_candidates.csv"), row.names = FALSE)
shortlist <- unique(rbind(winners[c("Component","Model")],
                         data.frame(Component = names(benchmark_names), Model = unname(benchmark_names))))
shortlist_paths <- do.call(rbind, lapply(seq_len(nrow(shortlist)), function(i) {
  component <- shortlist$Component[i]
  model <- shortlist$Model[i]
  data.frame(Component = component, Model = model, main[c("Origin","Target","Lead")],
             Forecast_USD_bn = models[[component]][[model]], Actual_USD_bn = y[[component]][match(main$Target, q)])
}))
write.csv(shortlist_paths, file.path(out, "shortlist_forecasts.csv"), row.names = FALSE)
write.csv(rolling, file.path(out, "rolling_choices.csv"), row.names = FALSE)
write.csv(rolling_summary, file.path(out, "rolling_selection_scores.csv"), row.names = FALSE)
write.csv(scores, file.path(out, "errors_by_origin_and_horizon.csv"), row.names = FALSE)
write.csv(data.frame(OLS_Fits = fits, NIR_Models = length(models$NIR),
  NIE_Models = length(models$NIE), COMP_Models = length(models$COMP)),
  file.path(out, "fit_counts.csv"), row.names = FALSE)
print(winners[winners$Scope %in% c("All 20", "Later seven"), ], row.names = FALSE, digits = 4)
print(rolling_summary, row.names = FALSE, digits = 4)

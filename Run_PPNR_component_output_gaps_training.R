# Training-only component backtest of output gaps and labor-market drivers.
# Run from the project root. Source dates end in 2024 Q2.
input <- file.path("data_splits", "training_macro", "output_gap_indicators")
output <- file.path("results", "ppnr_component_output_gaps_training")
dir.create(output, showWarnings = FALSE, recursive = TRUE)
window <- 32L
horizon <- 9L
quarter <- function(date) {
  date <- as.Date(date)
  paste(format(date, "%Y"), paste0("Q", (as.integer(format(date, "%m")) - 1L) %/% 3L + 1L))
}
quarter_number <- function(q) as.integer(substr(q, 1L, 4L)) * 4L + as.integer(substr(q, 7L, 7L))
series <- function(id) {
  z <- read.csv(file.path(input, paste0(id, ".csv")), na.strings = c(".", ""))
  stopifnot(max(z$observation_date) <= "2024-06-30", !anyDuplicated(z$observation_date))
  ans <- tapply(z[[id]], quarter(z$observation_date), mean)
  stopifnot(all(is.finite(ans)), all(diff(quarter_number(names(ans))) == 1L))
  ans
}
lag_by <- function(x, k) c(rep(NA_real_, k), head(x, -k))
growth4 <- function(x) 100 * expm1(log(x) - log(lag_by(x, 4L)))
trailing <- function(x, n) as.numeric(stats::filter(x, rep(1 / n, n), sides = 1L))
real_gdp <- series("GDPC1")
potential <- series("GDPPOT")
stopifnot(identical(names(real_gdp), names(potential)))

# For every date, estimate the log trend using only data available by that
# date. The two fixed-growth paths anchor their level to the previous 40
# quarters. That anchor can gradually adjust after a recession.
fixed_growth_gap <- function(x, rate) {
  log_x <- log(x)
  slope <- log1p(rate) / 4
  t <- seq_along(x)
  anchor <- lag_by(trailing(log_x - slope * t, 40L), 1L)
  100 * expm1(log_x - (anchor + slope * t))
}
one_sided_hp_gap <- function(x, lambda = 1600) {
  log_x <- log(x)
  first_fit <- 32L
  result <- rep(NA_real_, length(x))
  for (i in seq.int(first_fit, length(x))) {
    d <- diff(diag(i), differences = 2L)
    trend <- solve(diag(i) + lambda * crossprod(d), log_x[seq_len(i)])
    result[i] <- 100 * expm1(log_x[i] - trend[i])
  }
  result
}

train <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv", check.names = FALSE)
q <- quarter(train$Date)
stopifnot(length(q) == 62L, tail(q, 1L) == "2024 Q2", all(diff(quarter_number(q)) == 1L))
select_train <- function(x, dates) {
  rows <- match(q, dates)
  stopifnot(!anyNA(rows), all(is.finite(x[rows])))
  unname(x[rows])
}
align <- function(x) select_train(x, names(x))
on_grid <- function(x, formula) select_train(formula(x), names(x))
wage <- series("CIU202520A000000I")
unrate <- series("UNRATE")
natural_rate <- series("NROU")
vacancies <- series("JTSJOL")
unemployed <- series("UNEMPLOY")
vacancy_ratio <- vacancies / unemployed[names(vacancies)]
drivers <- data.frame(
  "GDP gap vs 2% trend" = on_grid(real_gdp, function(x) fixed_growth_gap(x, .02)),
  "GDP gap vs 1.5% trend" = on_grid(real_gdp, function(x) fixed_growth_gap(x, .015)),
  "GDP gap, one-sided HP" = on_grid(real_gdp, one_sided_hp_gap),
  "CBO output gap (revised)" = align(100 * (real_gdp / potential - 1)),
  "GDP growth less 2%" = on_grid(real_gdp, function(x) growth4(x) - 2),
  "Bank-loan gap, one-sided HP" = on_grid(series("BUSLOANS"), one_sided_hp_gap),
  "Payroll gap, one-sided HP" = on_grid(series("PAYEMS"), one_sided_hp_gap),
  "Financial wage growth" = on_grid(wage, growth4),
  "Financial wage growth gap" = on_grid(wage, function(x) {
    g <- growth4(x)
    g - lag_by(trailing(g, 20L), 1L)
  }),
  "Unemployment gap (revised)" = align(unrate) - align(natural_rate),
  "Log vacancies per unemployed" = align(log(vacancy_ratio)),
  check.names = FALSE)
families <- setNames(c(rep("GDP", 5L), "Credit", rep("Labor", 5L)), names(drivers))

# Convert the same Y-9C compensation field and accounting units as the
# existing split model. Keep non-compensation costs as a separate line.
archive <- read.csv("y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv",
                    nrows = nrow(train), check.names = FALSE)
stopifnot(identical(archive$ReportDate, train$Date), all(archive$RSSD_ID == 2162966))
quarterly <- function(x) {
  flow <- c(NA_real_, diff(x))
  q1 <- endsWith(q, "Q1")
  flow[q1] <- x[q1]
  flow / 1e6
}
outcome <- data.frame(II = quarterly(archive$BHCK4107), IE = quarterly(archive$BHCK4073),
                      NIR = quarterly(archive$BHCK4079), NIE = quarterly(archive$BHCK4093),
                      COMP = quarterly(archive$BHCK4135))
stopifnot(all(as.matrix(outcome) > 0),
          max(abs(outcome$II - outcome$IE + outcome$NIR - outcome$NIE - train$PPNR / 1e6)) < 1e-9)
noncomp <- outcome$NIE - outcome$COMP
stopifnot(all(noncomp > 0))
ref_raw <- read.csv("results/ppnr_rate_regime_training/forecasts.csv")
ref_raw <- subset(ref_raw, Origin <= "2022 Q1")
ref <- subset(ref_raw, Model == "Repeat last PPNR")
stopifnot(nrow(ref) == 180L, all(ref$Target <= "2024 Q2"))
origins <- match(unique(ref$Origin), q)
stopifnot(length(origins) == 20L, all(table(ref$Origin) == horizon), max(origins) + horizon == length(q))
target_rows <- match(ref$Target, q)
for (component in names(outcome)[1:4]) {
  stopifnot(max(abs(outcome[[component]][target_rows] - ref[[paste0("Actual_", component)]])) < 1e-9)
}
key <- function(z, lead = "Lead") paste(z$Origin, z$Target, z[[lead]])
aligned <- function(z, lead = "Lead") {
  stopifnot(identical(key(z, lead), key(ref)))
  z
}
split <- read.csv("results/ppnr_vintage_rates_noninterest/noninterest_component_predictions.csv")
split <- aligned(subset(split, Method == "Projected market"), "Horizon")
stopifnot(max(abs(split$Actual_Compensation - outcome$COMP[target_rows])) < 1e-9)
repair <- read.csv("results/ppnr_net_interest_repair/forecasts_and_component_errors.csv")
blend <- aligned(subset(repair, Origin <= "2022 Q1" & Model == "Repeat NII + blend NIR with 8Q average"))
legacy_var <- aligned(subset(ref_raw, Model == "Legacy VAR"))
selected_ols <- aligned(subset(ref_raw, Model == "Corrected OLS AR1"))
compact <- aligned(subset(ref_raw, Model == "Direct NII macro + compact"))

fits <- 0L
oscillatory <- 0L
ar2_fallbacks <- 0L
fit <- function(design, response) {
  full <- complete.cases(design, response)
  stopifnot(sum(full) >= 20L)
  model <- lm.fit(design[full, , drop = FALSE], response[full])
  fits <<- fits + 1L
  stopifnot(model$rank == ncol(design), all(is.finite(model$coefficients)))
  model$coefficients
}
macro_path <- function(history, order) {
  x <- tail(history, window)
  centered <- x - mean(x)
  z <- embed(centered, order + 1L)
  b <- fit(z[, -1L, drop = FALSE], z[, 1L])
  if (order == 1L) b <- max(-.93, min(.93, b))
  if (order == 2L) {
    roots <- polyroot(c(1, -b))
    if (any(Mod(roots) <= 1 / .97)) {
      ar2_fallbacks <<- ar2_fallbacks + 1L
      return(macro_path(history, 1L))
    }
    if (any(abs(Im(roots)) > 1e-8)) oscillatory <<- oscillatory + 1L
  }
  state <- rev(tail(centered, order))
  out <- numeric(horizon)
  for (h in seq_len(horizon)) {
    out[h] <- sum(b * state)
    state <- head(c(out[h], state), order)
  }
  mean(x) + out
}
# Both model types pair the response at t with the driver from before the
# relevant origin. The recursive model uses x[t-1], with origin inputs
# ending at o-1. Direct fits pair x[s-1] with outcomes through s+h <= o.
recursive <- function(history, driver = NULL, future = NULL) {
  o <- length(history)
  d <- c(NA_real_, diff(log(history)))
  rows <- tail(seq_len(o), window)
  x <- cbind(Intercept = 1, Lag = lag_by(d, 1L)[rows])
  if (!is.null(driver)) {
    driver <- as.matrix(driver)
    future <- as.matrix(future)
    driver_names <- paste0("Driver", seq_len(ncol(driver)))
    colnames(driver) <- driver_names
    x <- cbind(x, driver[rows, , drop = FALSE])
  }
  b <- fit(x, d[rows])
  previous <- tail(d, 1L)
  change <- numeric(horizon)
  for (h in seq_len(horizon)) {
    previous <- b[["Intercept"]] + b[["Lag"]] * previous
    if (!is.null(driver)) previous <- previous + sum(b[driver_names] * future[h, ])
    change[h] <- previous
  }
  tail(history, 1L) * exp(cumsum(change))
}
direct <- function(history, driver = NULL) {
  o <- length(history)
  prev_growth <- log(history) - log(lag_by(history, 4L))
  vapply(seq_len(horizon), function(h) {
    gap <- 4L * ceiling(h / 4L)
    starts <- seq.int(max(o - window + 1L, gap - h + 1L), o - h)
    response <- log(history[starts + h] / history[starts + h - gap])
    x <- cbind(Intercept = 1, Lag = prev_growth[starts])
    now <- c(Intercept = 1, Lag = prev_growth[o])
    if (!is.null(driver)) {
      x <- cbind(x, Driver = driver[starts])
      now <- c(now, Driver = driver[o])
    }
    b <- fit(x, response)
    history[o + h - gap] * exp(sum(now * b))
  }, numeric(1))
}
run_origin <- function(o) {
  known <- drivers[seq_len(o - 1L), , drop = FALSE]
  ar1 <- lapply(known, macro_path, order = 1L)
  ar2 <- lapply(known, macro_path, order = 2L)
  predicted <- lapply(outcome[seq_len(o), , drop = FALSE], function(history) {
    r <- list("Repeat last" = rep(tail(history, 1L), horizon),
              "Seasonal repeat" = rep(tail(history, 4L), length.out = horizon),
              "Trailing four mean" = rep(mean(tail(history, 4L)), horizon),
              "No macro | Recursive" = recursive(history), "No macro | Direct" = direct(history))
    for (name in names(known)) {
      x <- c(NA_real_, known[[name]])
      r[[paste(name, "| AR1 path")]] <- recursive(history, x, ar1[[name]])
      r[[paste(name, "| AR2 path")]] <- recursive(history, x, ar2[[name]])
      r[[paste(name, "| Direct")]] <- direct(history, x)
    }
    r
  })
  combos <- list("Financial wage growth + vacancies" = c("Financial wage growth", "Log vacancies per unemployed"),
                 "Financial wage growth + payroll gap" = c("Financial wage growth", "Payroll gap, one-sided HP"))
  for (name in names(combos)) {
    cols <- combos[[name]]
    x <- rbind(rep(NA_real_, length(cols)), as.matrix(known[cols]))
    future <- do.call(cbind, ar2[cols])
    predicted$COMP[[paste(name, "| AR2 path")]] <- recursive(outcome$COMP[seq_len(o)], x, future)
  }
  predicted
}
new <- lapply(origins, run_origin)
outcomes <- names(outcome)
pred <- setNames(lapply(outcomes, function(component) {
  models <- names(new[[1L]][[component]])
  setNames(lapply(models, function(model) {
    unlist(lapply(new, function(z) z[[component]][[model]]), use.names = FALSE)
  }), models)
}), outcomes)
for (component in outcomes[1:4]) {
  pred[[component]][["Legacy VAR"]] <- legacy_var[[paste0("Forecast_", component)]]
  pred[[component]][["Selected OLS AR1"]] <- selected_ols[[paste0("Forecast_", component)]]
}
pred$NIR[["Compact OLS"]] <- compact$Forecast_NIR
pred$NIR[["Eight-quarter revenue blend"]] <- blend$Forecast_NIR
pred$NIE[["Compact OLS"]] <- compact$Forecast_NIE
pred$NIE[["Existing split expense"]] <- split$NIE
pred$COMP[["Existing revenue-linked compensation"]] <- split$Compensation
pred[["NIE built from compensation"]] <- lapply(pred$COMP, function(x) x + split$Other_Cost)
outcome[["NIE built from compensation"]] <- outcome$NIE
stopifnot(max(abs(pred[["NIE built from compensation"]][["Existing revenue-linked compensation"]] -
                    split$NIE)) < 1e-8)
path_details <- do.call(rbind, lapply(names(pred), function(component) {
  a <- outcome[[component]][target_rows]
  do.call(rbind, lapply(names(pred[[component]]), function(model) {
    f <- pred[[component]][[model]]
    stopifnot(length(f) == 180L, all(is.finite(f)))
    data.frame(Component = component, Model = model, Origin = ref$Origin, Target = ref$Target,
               Lead = ref$Lead, Forecast = f, Actual = a, APE = 100 * abs(f / a - 1),
               AE = abs(f - a), Bias = f - a)
  }))
}))
early <- q[head(origins, 5L)]
late <- q[tail(origins, 7L)]
stopifnot(origins[5L] + horizon <= origins[14L])
scope <- function(x, where, label, doubled = FALSE) {
  z <- x[where, ]
  w <- if (doubled) 1 + (z$Origin %in% late) else rep(1, nrow(z))
  stats <- aggregate(z[c("APE", "AE", "Bias")] * w, z[c("Component", "Model")], sum)
  weights <- aggregate(w, z[c("Component", "Model")], sum)$x
  setNames(data.frame(Scope = label, stats[1:2], stats[3:5] / weights),
           c("Scope", "Component", "Model", "MAPE", "MAE_USD_bn", "Bias_USD_bn"))
}
label <- path_details$Origin
score <- rbind(scope(path_details, rep(TRUE, nrow(path_details)), "All 20"),
               scope(path_details, rep(TRUE, nrow(path_details)), "All 20, late 2x", TRUE),
               scope(path_details, label %in% early, "Early five"),
               scope(path_details, label %in% late, "Later seven"),
               scope(path_details, label %in% late & path_details$Lead >= 7L, "Later seven, Q7–9"))
driver_name <- sub(" \\| .*", "", score$Model)
score$Family <- unname(families[driver_name])
score$Family[startsWith(driver_name, "Financial wage growth +")] <- "Labor"
score$Family[is.na(score$Family)] <- "Reference"
score$Matched_Control <- ifelse(endsWith(score$Model, "| Direct"), "No macro | Direct", "No macro | Recursive")
score$Delta_MAPE_vs_matched_control <- NA_real_
for (i in which(score$Family != "Reference")) {
  control <- with(score, Component == Component[i] & Model == Matched_Control[i] & Scope == Scope[i])
  stopifnot(sum(control) == 1L)
  score$Delta_MAPE_vs_matched_control[i] <- score$MAPE[i] - score$MAPE[control]
}

write.csv(data.frame(Quarter = q, drivers, check.names = FALSE), file.path(output, "indicators.csv"), row.names = FALSE)
write.csv(path_details, file.path(output, "forecasts.csv"), row.names = FALSE)
write.csv(score, file.path(output, "scores.csv"), row.names = FALSE)
features <- data.frame(Quarter = q, Compensation_USD_bn = outcome$COMP,
                       Noninterest_expense_USD_bn = outcome$NIE, Share_pct = 100 * outcome$COMP / outcome$NIE)
write.csv(features, file.path(output, "compensation_share.csv"), row.names = FALSE)
# Descriptive finance wage check on identical rolling windows. Coefficients
# assess the sign of the association after controlling for lagged wage growth.
wage_growth <- drivers[["Financial wage growth"]]
wage_lag <- lag_by(wage_growth, 1L)
wage_link <- do.call(rbind, lapply(c("Log vacancies per unemployed", "Unemployment gap (revised)"), function(name) {
  tightness <- lag_by(drivers[[name]], 1L)
  do.call(rbind, lapply(origins, function(o) {
    rows <- tail(seq_len(o - 1L), window)
    design <- cbind(Intercept = 1, Wage_Lag = wage_lag[rows], Labor = tightness[rows])
    b <- fit(design, wage_growth[rows])
    data.frame(Indicator = name, Origin = q[o], Coefficient = unname(b["Labor"]))
  }))
}))
write.csv(wage_link, file.path(output, "wage_tightness_checks.csv"), row.names = FALSE)
cat("Fits:", fits, "| oscillatory AR(2) macro paths:", oscillatory, "| AR(2) fallbacks:", ar2_fallbacks, "\n")
print(summary(features$Share_pct))
for (component in unique(score$Component)) {
  cat("\n", component, "\n")
  z <- subset(score, Component == component & Scope == "All 20")
  cols <- c("Model", "MAPE", "MAE_USD_bn", "Delta_MAPE_vs_matched_control")
  print(head(z[order(z$MAPE), cols], 5), row.names = FALSE, digits = 4)
  print(head(z[order(z$MAE_USD_bn), cols], 2), row.names = FALSE, digits = 4)
  print(head(z[z$Family == "GDP", ][order(z$MAPE[z$Family == "GDP"]), cols], 1), row.names = FALSE, digits = 4)
  if (component %in% c("NIE","COMP","NIE built from compensation"))
    print(head(z[z$Family == "Labor", ][order(z$MAPE[z$Family == "Labor"]), cols], 2), row.names = FALSE, digits = 4)
}

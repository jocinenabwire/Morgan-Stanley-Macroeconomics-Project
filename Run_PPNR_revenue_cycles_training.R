# Training-only test of cyclical predictors for Morgan Stanley non-interest revenue.
# All new variants use the same repeat-last interest and compact expense paths.
input <- file.path("data_splits", "training_macro", "cycle_indicators")
output <- file.path("results", "ppnr_revenue_cycles_training")
dir.create(output, recursive = TRUE, showWarnings = FALSE)
window <- 32L
horizon <- 9L
quarter <- function(x) {
  x <- as.Date(x)
  paste(format(x, "%Y"), paste0("Q", (as.integer(format(x, "%m")) - 1L) %/% 3L + 1L))
}
period <- function(q) as.integer(substr(q, 1L, 4L)) + (as.integer(substr(q, 7L, 7L)) - 1L) / 4
lag_by <- function(x, k) c(rep(NA_real_, k), head(x, -k))
mean4 <- function(x) as.numeric(stats::filter(x, rep(.25, 4), sides = 1L))
growth4 <- function(x) 100 * (log(x) - log(lag_by(x, 4L)))
series <- function(id, monthly = FALSE, weekly = FALSE) {
  raw <- read.csv(file.path(input, paste0(id, ".csv")), na.strings = c(".", ""))
  raw$date <- as.Date(raw$observation_date)
  stopifnot(max(raw$date) <= as.Date("2024-06-30"), all(is.finite(raw[[id]])),
            !anyDuplicated(raw$date))
  group <- if (monthly || weekly) quarter(raw$date) else format(raw$date, "%Y-%m-%d")
  means <- tapply(raw[[id]], group, mean)
  if (!monthly && !weekly) names(means) <- quarter(names(means))
  means
}
train <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv", check.names = FALSE)
q <- quarter(train$Date)
stopifnot(length(q) == 62L, tail(q, 1L) == "2024 Q2")
y <- train[["Total noninterest income"]] / 1e6
macro <- read.csv("2025-Table_1A_Historic_Domestic.csv", nrows = 194L, check.names = FALSE)
balance <- read.csv("Morgan_Stanley_Balance_Sheet.csv", nrows = 62L, check.names = FALSE)
stopifnot(identical(balance$Date, q), tail(macro$Date, 1L) == "2024 Q2")
a <- macro[match(q, macro$Date), ]
treasury <- series("BOGZ1FA313161105Q")
gdp <- series("GDP")
stopifnot(identical(names(treasury), names(gdp)))
issuance_share <- treasury / (gdp * 10) # SAAR millions / SAAR billions, expressed in percent
bank_credit <- series("BUSLOANS", monthly = TRUE)
payroll <- series("PAYEMS", monthly = TRUE)
macro_gdp <- (1 + a[["Real GDP growth"]] / 100)^.25 - 1
features <- data.frame(
  "Chicago Fed activity" = unname(series("CFNAI", monthly = TRUE)[q]),
  "Real GDP growth" = 100 * (exp(4 * mean4(log1p(macro_gdp))) - 1),
  "Credit tightness" = unname(series("NFCICREDIT", weekly = TRUE)[q]),
  "C&I bank-loan growth" = growth4(bank_credit)[match(q, names(bank_credit))],
  "Payroll growth" = growth4(payroll)[match(q, names(payroll))],
  "Unemployment change" = a[["Unemployment rate"]] - lag_by(a[["Unemployment rate"]], 4L),
  "Treasury net issuance/GDP" = mean4(issuance_share)[match(q, names(issuance_share))],
  "Treasury net issuance pulse" = (issuance_share - lag_by(mean4(issuance_share), 1L))[match(q, names(issuance_share))],
  "MS trading asset growth" = growth4(balance[["Trading assets"]]),
  "MS total asset growth" = growth4(balance[["Total assets"]]),
  check.names = FALSE
)
family <- setNames(rep(c("Business", "Credit", "Employment", "Treasury", "Balance sheet"), each = 2L),
                   names(features))

archive <- read.csv("results/ppnr_net_interest_repair/forecasts_and_component_errors.csv")
archive <- subset(archive, Origin <= "2022 Q1")
reference <- subset(archive, Model == "Repeat NII + compact")
repeat_last <- subset(archive, Model == "Repeat last PPNR")
blend <- subset(archive, Model == "Repeat NII + blend NIR with 8Q average")
key <- function(x) paste(x$Origin, x$Target, x$Lead)
stopifnot(identical(key(reference), key(repeat_last)), identical(key(reference), key(blend)),
          all(reference$Target <= "2024 Q2"), nrow(reference) == 180L,
          max(abs(reference$Forecast_NII + reference$Forecast_NIR - reference$Forecast_NIE - reference$Forecast_PPNR)) < 1e-8)
origins <- match(unique(reference$Origin), q)
stopifnot(length(origins) == 20L, all(reference$Actual_NIR > 0), all(reference$Actual_PPNR != 0))
fits <- 0L

# Use release-lagged inputs. A regression for quarter t uses the driver from
# t-1. For forecasting at origin o, observe drivers only through o-1 and
# project every required regressor recursively with an AR(1).
project_driver <- function(history) {
  x <- tail(history, window)
  x <- x[which(is.finite(x))[1L]:length(x)]
  stopifnot(length(x) >= 28L, all(is.finite(x)))
  b <- lm.fit(cbind(1, head(x, -1L)), tail(x, -1L))$coefficients
  fits <<- fits + 1L
  phi <- max(-.9, min(.9, b[2L]))
  center <- mean(x)
  center + phi^seq_len(horizon) * (tail(x, 1L) - center)
}
predict_revenue <- function(history, driver, future_driver, form) {
  o <- length(history)
  response <- if (form == "Dollar change") c(NA_real_, diff(history)) else growth4(history) / 100
  lag <- lag_by(response, 1L)
  rows <- tail(seq_len(o), window)
  design <- cbind(Intercept = 1, Lag = lag[rows])
  if (!is.null(driver)) design <- cbind(design, Driver = driver[rows])
  complete <- complete.cases(design, response[rows])
  stopifnot(sum(complete) >= 28L)
  fit <- lm.fit(design[complete, , drop = FALSE], response[rows][complete])
  fits <<- fits + 1L
  b <- fit$coefficients
  stopifnot(fit$rank == length(b), all(is.finite(b)), abs(b[["Lag"]]) < 1)
  lag_value <- response[o]
  path <- c(history, numeric(horizon))
  for (h in seq_len(horizon)) {
    lag_value <- b[["Intercept"]] + b[["Lag"]] * lag_value
    if (!is.null(driver)) lag_value <- lag_value + b[["Driver"]] * future_driver[h]
    path[o + h] <- if (form == "Dollar change") path[o + h - 1L] + lag_value else
      path[o + h - 4L] * exp(lag_value)
  }
  tail(path, horizon)
}
# Direct models learn a separate response at each lead using pairs whose
# future revenue was already observed by the fitting cutoff. The denominator
# is the last observed revenue from the same calendar quarter.
predict_direct_revenue <- function(history, driver = NULL) {
  o <- length(history)
  trend <- growth4(history) / 100
  vapply(seq_len(horizon), function(h) {
    gap <- 4L * ceiling(h / 4L)
    starts <- seq.int(max(o - window + 1L, gap - h + 1L), o - h)
    response <- log(history[starts + h] / history[starts + h - gap])
    design <- cbind(Intercept = 1, Recent_Growth = trend[starts])
    current <- c(Intercept = 1, Recent_Growth = trend[o])
    if (!is.null(driver)) {
      design <- cbind(design, Driver = driver[starts])
      current <- c(current, Driver = driver[o])
    }
    complete <- complete.cases(design, response)
    stopifnot(sum(complete) >= 20L)
    fit <- lm.fit(design[complete, , drop = FALSE], response[complete])
    fits <<- fits + 1L
    stopifnot(fit$rank == length(current), all(is.finite(fit$coefficients)))
    history[o + h - gap] * exp(sum(current * fit$coefficients))
  }, numeric(1))
}
predict_at_origin <- function(o) {
  history <- y[seq_len(o)]
  history_drivers <- features[seq_len(o - 1L), , drop = FALSE]
  future_driver <- lapply(history_drivers, project_driver)
  g <- log(mean(tail(history, 4L)) / mean(head(tail(history, 8L), 4L))) / 4
  paths <- list("Seasonal repeat revenue" = rep(tail(history, 4L), length.out = horizon),
                "Damped recent revenue trend" = tail(history, 1L) *
                  exp(g * cumsum(.85^(0:(horizon - 1L)))))
  for (form in c("Dollar change", "Year-on-year growth")) {
    paths[[paste("No cycle", form, sep = " | ")]] <- predict_revenue(history, NULL, NULL, form)
    for (name in names(features)) {
      lagged_driver <- c(NA_real_, history_drivers[[name]])
      id <- paste(name, form, sep = " | ")
      paths[[id]] <- predict_revenue(history, lagged_driver, future_driver[[name]], form)
    }
  }
  paths[["No cycle | Direct by horizon"]] <- predict_direct_revenue(history)
  for (name in names(features)) {
    id <- paste(name, "Direct by horizon", sep = " | ")
    paths[[id]] <- predict_direct_revenue(history, c(NA_real_, history_drivers[[name]]))
  }
  paths
}
predicted <- lapply(origins, predict_at_origin)
path_names <- names(predicted[[1L]])
paths <- setNames(lapply(path_names, function(model) unlist(lapply(predicted, "[[", model))), path_names)
paths <- c(list("Repeat last PPNR" = repeat_last$Forecast_NIR, "Compact OLS" = reference$Forecast_NIR,
                "Eight-quarter revenue blend" = blend$Forecast_NIR), paths)
meta <- data.frame(Model = names(paths), Family = "Benchmark", Form = "Existing",
                   stringsAsFactors = FALSE)
for (i in seq_len(nrow(meta))) {
  bits <- strsplit(meta$Model[i], " | ", fixed = TRUE)[[1L]]
  if (length(bits) == 2L) {
    meta$Family[i] <- if (bits[1L] == "No cycle") "No cycle" else family[[bits[1L]]]
    meta$Form[i] <- bits[2L]
  }
}
scoring <- function(label, revenue, expenses = reference$Forecast_NIE) {
  new_ppnr <- reference$Forecast_NII + revenue - expenses
  data.frame(Model = label, Origin = reference$Origin, Target = reference$Target, Lead = reference$Lead,
    Forecast_NIR = revenue, Actual_NIR = reference$Actual_NIR, Forecast_PPNR = new_ppnr,
    Actual_PPNR = reference$Actual_PPNR,
    NIR_APE = 100 * abs(revenue / reference$Actual_NIR - 1),
    NIR_AE = abs(revenue - reference$Actual_NIR),
    PPNR_APE = 100 * abs(new_ppnr / reference$Actual_PPNR - 1),
    PPNR_AE = abs(new_ppnr - reference$Actual_PPNR))
}
data <- do.call(rbind, lapply(names(paths), function(model) {
  expense <- if (model == "Repeat last PPNR") repeat_last$Forecast_NIE else reference$Forecast_NIE
  scoring(model, paths[[model]], expense)
}))
scores <- function(data, membership, title, aggregate_by_target = FALSE) {
  z <- data[membership, ]
  measure <- c("NIR_APE", "NIR_AE", "PPNR_APE", "PPNR_AE")
  if (aggregate_by_target) {
    z <- aggregate(z[measure], z[c("Model", "Target")], mean)
  }
  r <- aggregate(z[measure], list(Model = z$Model), mean)
  data.frame(Scope = title, Rows_per_Model = sum(z$Model == r$Model[1L]), r)
}
p <- period(data$Target)
scored <- rbind(
  scores(data, rep(TRUE, nrow(data)), "All 20 origins"),
  scores(data, data$Origin >= "2020 Q3", "Later 7 origins"),
  scores(data, data$Lead >= 7L, "All 20, quarters 7–9"),
  scores(data, data$Origin >= "2020 Q3" & data$Lead >= 7L, "Later 7, quarters 7–9"),
  scores(data, p >= 2017.5 & p <= 2018.75, "Earlier hiking quarters", TRUE),
  scores(data, p >= 2022 & p <= 2023.5, "Later hiking quarters", TRUE))
scored <- merge(scored, meta, by = "Model", sort = FALSE)

# Freeze a candidate on the first five complete origins. The last of those
# outcomes predates the first target in the seven later forecasts.
early <- q[head(origins, 5L)]
stopifnot(max(origins[1:5]) + horizon <= min(tail(origins, 7L)))
select <- scores(data, data$Origin %in% early & data$Model != "Repeat last PPNR",
                 "Early 5 selection")
winner <- select$Model[which.min(select$NIR_APE)]
late_scores <- subset(scored, Scope == "Later 7 origins")
fixed_check <- late_scores[late_scores$Model %in% c(winner, "Compact OLS",
                                                   "Eight-quarter revenue blend", "Repeat last PPNR"), ]
write.csv(data, file.path(output, "forecasts.csv"), row.names = FALSE)
write.csv(scored, file.path(output, "scores.csv"), row.names = FALSE)
write.csv(fixed_check, file.path(output, "early_selected_late_scores.csv"), row.names = FALSE)
cat("New AR and OLS fits:", fits, "\nEarly fixed revenue winner:", winner, "\n")
for (s in unique(scored$Scope)) {
  cat("\n", s, "\n")
  subset <- scored[scored$Scope == s, ]
  print(head(subset[order(subset$NIR_APE), c("Model", "NIR_APE", "PPNR_APE", "NIR_AE", "PPNR_AE")], 8L),
        row.names = FALSE, digits = 4)
}
print(fixed_check, row.names = FALSE, digits = 4)

# Compare GDP additions to the frozen NIR equation across all 20 training origins.
# Realized future GDP is used only in the explicitly labelled diagnostic.
source("Frozen_PPNR_noninterest_income.R")
source("OLS_origin_predictors.R")
out <- file.path("results", "ppnr_frozen_nir_gdp_gap")
dir.create(out, recursive = TRUE, showWarnings = FALSE)
window <- 32L
horizon <- 9L
quarter <- function(x) {
  d <- as.Date(x)
  paste(format(d, "%Y"), paste0("Q", (as.integer(format(d, "%m")) - 1L) %/% 3L + 1L))
}
lag_by <- function(x, n) c(rep(NA_real_, n), head(x, -n))
change <- function(x) c(NA_real_, diff(x))
train <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv", check.names = FALSE)
q <- quarter(train$Date)
stopifnot(length(q) == 62L, tail(q, 1L) == "2024 Q2")
y <- train[["Total noninterest income"]] / 1e6
macro <- read_ppnr_origin_sources(q)$Macroeconomic
equity <- macro[["Dow Jones Total Stock Market Index (Level)"]]
gaps <- read.csv("results/ppnr_component_output_gaps_training/indicators.csv", check.names = FALSE)
credit_raw <- read.csv("data_splits/training_macro/cycle_indicators/NFCICREDIT.csv")
credit <- with(credit_raw, tapply(NFCICREDIT, quarter(observation_date), mean))
stopifnot(identical(gaps$Quarter, q), max(credit_raw$observation_date) <= "2024-06-30")
controls <- data.frame(Credit_tightness = unname(credit[q]),
                       Vacancies = gaps[["Log vacancies per unemployed"]],
                       Wage_growth = gaps[["Financial wage growth"]])
gdp <- list(HP = gaps[["GDP gap, one-sided HP"]], Trend2 = gaps[["GDP gap vs 2% trend"]],
            Growth = gaps[["GDP growth less 2%"]])
stopifnot(all(is.finite(c(as.matrix(controls), unlist(gdp)))))

# Use the same centered AR(2) and fallback as the frozen model.
project <- function(x, steps, p = 2L) {
  observed <- tail(x, window)
  center <- mean(observed)
  z <- embed(observed - center, p + 1L)
  f <- stats::lm.fit(z[, -1L, drop = FALSE], z[, 1L])
  if (f$rank != p || any(!is.finite(f$coefficients))) return(rep(tail(observed, 1L), steps))
  phi <- f$coefficients
  if (p == 2L && any(Mod(polyroot(c(1, -phi))) <= 1 / .97)) return(project(x, steps, 1L))
  if (p == 1L) phi <- max(-.93, min(.93, phi))
  state <- rev(tail(observed - center, p))
  result <- numeric(steps)
  for (i in seq_len(steps)) {
    result[i] <- sum(phi * state)
    state <- head(c(result[i], state), p)
  }
  center + result
}
# Recovery is a change in the same gap. Forecast it from the projected gap
# level so the state and change do not give inconsistent paths.
derive <- function(x, terms) {
  columns <- list(Level = x, Change1Q = x - lag_by(x, 1L), Change4Q = x - lag_by(x, 4L))
  as.data.frame(columns[terms])
}
specs <- list(
  "HP gap level" = list(Series = "HP", Terms = "Level"),
  "HP gap quarterly change" = list(Series = "HP", Terms = "Change1Q"),
  "HP gap year-on-year change" = list(Series = "HP", Terms = "Change4Q"),
  "HP gap level + quarterly change" = list(Series = "HP", Terms = c("Level", "Change1Q")),
  "HP gap level + year-on-year change" = list(Series = "HP", Terms = c("Level", "Change4Q")),
  "2% trend gap level" = list(Series = "Trend2", Terms = "Level"),
  "2% trend gap quarterly change" = list(Series = "Trend2", Terms = "Change1Q"),
  "2% trend gap year-on-year change" = list(Series = "Trend2", Terms = "Change4Q"),
  "2% trend gap level + quarterly change" = list(Series = "Trend2", Terms = c("Level", "Change1Q")),
  "2% trend gap level + year-on-year change" = list(Series = "Trend2", Terms = c("Level", "Change4Q")),
  "GDP year-on-year growth less 2%" = list(Series = "Growth", Terms = "Level"))

saved <- read.csv("results/ppnr_noninterest_cycle_combinations_training/shortlist_forecasts.csv")
id <- "Augment compact | Credit_tightness + Vacancies + Wage_growth | AR2 | 100% adjustment"
frozen <- subset(saved, Component == "NIR" & Model == id)
reference <- subset(saved, Component == "NIR" & Model == "Eight-quarter revenue blend")
fields <- c("Origin", "Target", "Lead")
key <- function(x) do.call(paste, x[fields])
stopifnot(nrow(frozen) == 180L, identical(key(frozen), key(reference)),
          all(table(frozen$Origin) == horizon), max(frozen$Target) == "2024 Q2")
origins <- match(unique(frozen$Origin), q)
stopifnot(length(origins) == 20L, max(origins) + horizon == length(q), all(diff(origins) == 1L))

predict_path <- function(history, beta, x) {
  last <- tail(change(history), 1L)
  deltas <- numeric(horizon)
  force <- as.vector(as.matrix(x) %*% beta[names(x)])
  for (h in seq_len(horizon)) {
    last <- force[h] + beta[["Lag"]] * last
    deltas[h] <- last
  }
  (tail(history, 1L) + cumsum(deltas) + mean(tail(history, 8L))) / 2
}

run_origin <- function(o) {
  train_rows <- seq.int(o - window + 1L, o)
  history <- y[seq_len(o)]
  response <- change(history)
  known <- seq_len(o - 1L)
  main_x <- cbind(Intercept = 1, Equity = change(100 * log(equity))[train_rows],
                  Lag = lag_by(response, 1L)[train_rows], controls[train_rows - 1L, ])
  main_future <- data.frame(Intercept = 1, Equity = 0,
                            as.data.frame(lapply(controls[known, ], project, steps = horizon)))
  base_fit <- lm.fit(as.matrix(main_x), response[train_rows])
  base <- predict_path(history, base_fit$coefficients, main_future)
  check <- forecast_frozen_noninterest_income(history, equity[seq_len(o)], controls[known, ])
  stopifnot(max(abs(base - check)) < 1e-9)
  targets <- o + seq_len(horizon)
  add <- function(model, mode, f) data.frame(
    Model = model, GDP_Path = mode, Origin = q[o], Target = q[targets],
    Lead = seq_len(horizon), Forecast_USD_bn = f, Actual_USD_bn = y[targets])
  base_rows <- add("Frozen cycle model", "Projected", base)
  archived_blend <- reference$Forecast_USD_bn[reference$Origin == q[o]]
  bench_rows <- add("Eight-quarter blend", "Projected", archived_blend)
  tested <- lapply(names(specs), function(name) {
    s <- specs[[name]]
    series <- gdp[[s$Series]]
    past <- series[known]
    lagged <- derive(past, s$Terms)[train_rows - 1L, , drop = FALSE]
    train_x <- cbind(main_x, lagged)
    valid <- complete.cases(train_x, response[train_rows])
    stopifnot(sum(valid) >= 29L)
    f <- lm.fit(as.matrix(train_x[valid, ]), response[train_rows][valid])
    stopifnot(f$rank == ncol(train_x), all(is.finite(f$coefficients)), abs(f$coefficients["Lag"]) < 1)
    projected_gdp <- tail(derive(c(past, project(past, horizon)), s$Terms), horizon)
    realized_gdp <- derive(series, s$Terms)[targets - 1L, , drop = FALSE]
    rbind(add(name, "Projected", predict_path(history, f$coefficients, cbind(main_future, projected_gdp))),
          add(name, "Realized diagnostic", predict_path(history, f$coefficients, cbind(main_future, realized_gdp))))
  })
  do.call(rbind, c(list(base_rows, bench_rows), tested))
}
forecasts <- do.call(rbind, lapply(origins, run_origin))
base <- subset(forecasts, Model == "Frozen cycle model")
stopifnot(identical(key(base), key(frozen)), all(forecasts$Target <= "2024 Q2"),
          max(abs(base$Forecast_USD_bn - frozen$Forecast_USD_bn)) < 1e-8,
          max(abs(base$Actual_USD_bn - frozen$Actual_USD_bn)) < 1e-8,
          all(forecasts$Actual_USD_bn > 0))
forecasts$AE_USD_bn <- with(forecasts, abs(Forecast_USD_bn - Actual_USD_bn))
forecasts$APE <- with(forecasts, 100 * AE_USD_bn / Actual_USD_bn)
scopes <- list("All 20" = rep(TRUE, nrow(forecasts)),
               "All 20, quarters 7–9" = forecasts$Lead >= 7L,
               "Earlier 13" = forecasts$Origin < "2020 Q3",
               "Later seven" = forecasts$Origin >= "2020 Q3",
               "Later seven, quarters 7–9" = forecasts$Origin >= "2020 Q3" & forecasts$Lead >= 7L)
scored <- do.call(rbind, lapply(names(scopes), function(s) {
  x <- forecasts[scopes[[s]], ]
  stats <- aggregate(x[c("APE","AE_USD_bn")], x[c("Model","GDP_Path")], mean)
  out <- data.frame(Scope = s, stats)
  names(out)[4:5] <- c("MAPE","MAE_USD_bn")
  out
}))
scores_by_origin <- aggregate(forecasts[c("APE","AE_USD_bn")],
                              forecasts[c("Model","GDP_Path","Origin")], mean)
direction <- function(z) {
  d <- z[order(z$Lead), ]
  y <- diff(d$Actual_USD_bn[c(1, horizon)])
  f <- diff(d$Forecast_USD_bn[c(1, horizon)])
  data.frame(Model = d$Model[1L], GDP_Path = d$GDP_Path[1L], Origin = d$Origin[1L],
             Actual_Q9_minus_Q1 = y, Forecast_Q9_minus_Q1 = f,
             Direction_Matched = sign(y) == sign(f))
}
directions <- do.call(rbind, lapply(split(forecasts, forecasts[c("Model","GDP_Path","Origin")],
                                           drop = TRUE), direction))
# A separate screen fixes the GDP version on the first five complete paths.
# Their final observed target is at or before the first later forecast origin.
first_five <- q[head(origins, 5L)]
stopifnot(origins[5L] + horizon <= origins[14L])
choice_rows <- subset(forecasts, GDP_Path == "Projected" & Model %in% names(specs) & Origin %in% first_five)
choice_scores <- aggregate(APE ~ Model, choice_rows, mean)
early_choice <- choice_scores$Model[which.min(choice_scores$APE)]
early_check <- subset(scored, GDP_Path == "Projected" &
  Model %in% c(early_choice, "Frozen cycle model", "Eight-quarter blend") &
  Scope %in% c("Later seven", "Later seven, quarters 7–9"))
write.csv(transform(early_check, Candidate_Chosen_On_Early_Five = early_choice),
          file.path(out, "early_selection_check.csv"), row.names = FALSE)
write.csv(forecasts, file.path(out, "forecasts.csv"), row.names = FALSE)
write.csv(scored, file.path(out, "scores.csv"), row.names = FALSE)
write.csv(scores_by_origin, file.path(out, "scores_by_origin.csv"), row.names = FALSE)
write.csv(directions, file.path(out, "direction.csv"), row.names = FALSE)
main <- subset(scored, Scope == "All 20")
print(main[order(main$GDP_Path, main$MAPE), ], row.names = FALSE, digits = 4)

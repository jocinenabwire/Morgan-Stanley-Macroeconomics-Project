# Run from the handoff root. Inputs are frozen forecasts in USD billions.
args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 2L) {
  stop("Usage: Rscript --vanilla final_evaluation/score_holdout.R FORECASTS.csv OUTPUT_DIR")
}

components <- c(
  II = "Total interest income", IE = "Total interest expense",
  NIR = "Total noninterest income", NIE = "Total noninterest expense"
)
dates <- as.character(seq(as.Date("2024-10-01"), by = "quarter", length.out = 9L) - 1L)
benchmark <- "Repeat last PPNR and components"
paths <- read.csv(args[1L], stringsAsFactors = FALSE)
if (!identical(names(paths), c("Model", "Date", names(components))) || nrow(paths) == 0L ||
    anyNA(paths$Model) || any(!nzchar(trimws(paths$Model))) || benchmark %in% paths$Model) {
  stop("Provide Model,Date,II,IE,NIR,NIE with nonempty, non-reserved model names.")
}
by_model <- split(paths, paths$Model)
for (model in names(by_model)) {
  path <- by_model[[model]]
  if (!identical(sort(path$Date), dates) ||
      !all(vapply(path[names(components)], is.numeric, logical(1))) ||
      any(!is.finite(as.matrix(path[names(components)])))) {
    stop(sprintf("Model %s must have one finite USD-bn forecast for every test date.", model))
  }
}

# Open outcomes only after all forecast files have been submitted and validated.
holdout <- read.csv("final_evaluation/test_y9c_outcomes_2024Q3_2026Q3.csv", check.names = FALSE)
train <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv", check.names = FALSE)
stopifnot(identical(holdout$Date, dates), identical(tail(train$Date, 1L), "2024-06-30"))
actual <- setNames(holdout[unname(components)] / 1e6, names(components))
last <- setNames(tail(train[unname(components)], 1L) / 1e6, names(components))
by_model[[benchmark]] <- data.frame(Date = dates, last[rep(1L, length(dates)), ])

add_totals <- function(values) {
  values$Net_interest <- values$II - values$IE
  values$Net_noninterest <- values$NIR - values$NIE
  values$PPNR <- values$Net_interest + values$Net_noninterest
  values
}

actual <- add_totals(actual)
stopifnot(max(abs(actual$PPNR - holdout$PPNR / 1e6)) < 1e-8)
errors <- lapply(names(by_model), function(model) {
  path <- by_model[[model]]
  forecast <- add_totals(path[match(dates, path$Date), names(components)])
  do.call(rbind, lapply(names(actual), function(series) {
    error <- forecast[[series]] - actual[[series]]
    denominator <- abs(actual[[series]])
    denominator[denominator == 0] <- NA_real_
    data.frame(
      Model = model, Series = series, Date = dates, Horizon = seq_along(dates),
      Actual_USD_bn = actual[[series]], Forecast_USD_bn = forecast[[series]],
      Error_USD_bn = error, APE_pct = 100 * abs(error) / denominator
    )
  }))
})
quarterly <- do.call(rbind, errors)
groups <- split(quarterly, list(quarterly$Model, quarterly$Series), drop = TRUE)
scores <- do.call(rbind, lapply(groups, function(group) {
  data.frame(
    Model = group$Model[1L], Series = group$Series[1L], Origins = 1L,
    Quarters = nrow(group), MAPE_count = sum(is.finite(group$APE_pct)),
    MAPE_pct = mean(group$APE_pct, na.rm = TRUE), MAE_USD_bn = mean(abs(group$Error_USD_bn)),
    Bias_USD_bn = mean(group$Error_USD_bn), Cumulative_error_USD_bn = sum(group$Error_USD_bn)
  )
}))
dir.create(args[2L], recursive = TRUE, showWarnings = FALSE)
write.csv(quarterly, file.path(args[2L], "quarterly_errors.csv"), row.names = FALSE)
write.csv(scores, file.path(args[2L], "nine_quarter_scores.csv"), row.names = FALSE)

# Refit and plot the frozen model on the seven later training origins.
# Source from the project root in RStudio. Scoring and estimation stop at 2024 Q2.
source("Frozen_PPNR_noninterest_income.R")
source("OLS_origin_predictors.R")
source_dir <- file.path("results", "ppnr_noninterest_cycle_combinations_training")
out <- file.path("results", "ppnr_frozen_noninterest_income")
dir.create(out, recursive = TRUE, showWarnings = FALSE)

quarter <- function(x) {
  x <- as.Date(x)
  paste(format(x, "%Y"), paste0("Q", (as.integer(format(x, "%m")) - 1L) %/% 3L + 1L))
}
train <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv", check.names = FALSE)
q <- quarter(train$Date)
stopifnot(length(q) == 62L, tail(q, 1L) == "2024 Q2")
revenue <- train[["Total noninterest income"]] / 1e6
market <- read_ppnr_origin_sources(q)$Macroeconomic[["Dow Jones Total Stock Market Index (Level)"]]
gaps <- read.csv("results/ppnr_component_output_gaps_training/indicators.csv", check.names = FALSE)
credit <- read.csv("data_splits/training_macro/cycle_indicators/NFCICREDIT.csv")
stopifnot(identical(gaps$Quarter, q), max(credit$observation_date) <= "2024-06-30")
credit <- with(credit, tapply(NFCICREDIT, quarter(observation_date), mean))
features <- data.frame(
  Credit_tightness = unname(credit[q]),
  Vacancies = gaps[["Log vacancies per unemployed"]],
  Wage_growth = gaps[["Financial wage growth"]])
stopifnot(all(is.finite(as.matrix(features))))

id <- "Augment compact | Credit_tightness + Vacancies + Wage_growth | AR2 | 100% adjustment"
saved <- read.csv(file.path(source_dir, "shortlist_forecasts.csv"))
later <- subset(saved, Component == "NIR" & Origin >= "2020 Q3" & Origin <= "2022 Q1")
reference <- subset(later, Model == "Eight-quarter revenue blend")
archived <- subset(later, Model == id)
key <- function(d) paste(d$Origin, d$Target, d$Lead)
stopifnot(identical(key(reference), key(archived)), nrow(archived) == 63L,
          all(table(archived$Origin) == 9L), all(archived$Target <= "2024 Q2"))
origins <- match(unique(archived$Origin), q)

forecasts <- do.call(rbind, lapply(origins, function(o) {
  target <- o + seq_len(9L)
  z <- forecast_frozen_noninterest_income(revenue[seq_len(o)], market[seq_len(o)],
                                           features[seq_len(o - 1L), ])
  data.frame(Origin = q[o], Target = q[target], Lead = seq_len(9L),
             Frozen_Forecast_USD_bn = z, Actual_USD_bn = revenue[target])
}))
stopifnot(identical(key(forecasts), key(archived)),
          max(abs(forecasts$Frozen_Forecast_USD_bn - archived$Forecast_USD_bn)) < 1e-8,
          max(abs(forecasts$Actual_USD_bn - archived$Actual_USD_bn)) < 1e-8)
forecasts$Eight_Quarter_Blend_USD_bn <- reference$Forecast_USD_bn
mape <- function(y, a) 100 * mean(abs(y / a - 1))
delta <- function(y) tail(y, 1L) - y[1L]
path_scores <- do.call(rbind, lapply(unique(forecasts$Origin), function(o) {
  d <- subset(forecasts, Origin == o)
  data.frame(Origin = o, First_Target = head(d$Target, 1L), Last_Target = tail(d$Target, 1L),
             Actual_Q9_minus_Q1_USD_bn = delta(d$Actual_USD_bn),
             Frozen_Q9_minus_Q1_USD_bn = delta(d$Frozen_Forecast_USD_bn),
             Blend_Q9_minus_Q1_USD_bn = delta(d$Eight_Quarter_Blend_USD_bn),
             Frozen_MAPE = mape(d$Frozen_Forecast_USD_bn, d$Actual_USD_bn),
             Blend_MAPE = mape(d$Eight_Quarter_Blend_USD_bn, d$Actual_USD_bn))
}))
write.csv(forecasts, file.path(out, "later_training_forecasts.csv"), row.names = FALSE)
write.csv(path_scores, file.path(out, "later_training_path_scores.csv"), row.names = FALSE)

draw <- function(d, scores) {
  ink <- "#192D43"
  muted <- "#526679"
  blue <- "#1678A7"
  gray <- "#8696A6"
  grid <- "#E1EAF0"
  old <- par(mfrow = c(2, 4), oma = c(4.3, .55, 5.35, .55),
             mar = c(3.0, 3.45, 2.2, 1), las = 1)
  on.exit(par(old))
  cols <- c("Actual_USD_bn", "Eight_Quarter_Blend_USD_bn", "Frozen_Forecast_USD_bn")
  limits <- range(d[cols])
  limits <- c(floor(limits[1L] - .12), ceiling(limits[2L] + .65))
  panels <- lapply(unique(d$Origin), function(origin) subset(d, Origin == origin))
  pooled <- aggregate(d[cols], list(Lead = d$Lead), mean)
  panels[[8L]] <- pooled
  for (i in seq_along(panels)) {
    z <- panels[[i]]
    plot(z$Lead, z$Actual_USD_bn, type = "n", ylim = limits, bty = "n",
         axes = FALSE, xlab = "", ylab = "")
    ticks <- pretty(limits, n = 4)
    abline(h = ticks, col = grid)
    if (i %% 4L == 1L) {
      axis(2, at = ticks, lwd = 0, col.axis = muted, cex.axis = .83)
      mtext("USD billions", side = 2, line = 2.0, cex = .81, las = 0, col = muted)
    }
    x <- c(1, 5, 9)
    axis(1, at = x, labels = if (i < 8L) z$Target[x] else paste("Q", x, sep = ""),
         lwd = 0, cex.axis = .76, col.axis = muted)
    lines(z$Lead, z$Actual_USD_bn, type = "o", lwd = 2.3, pch = 16, cex = .60, col = ink)
    lines(z$Lead, z$Eight_Quarter_Blend_USD_bn, lty = 2, lwd = 2.0, col = gray)
    lines(z$Lead, z$Frozen_Forecast_USD_bn, type = "o", lwd = 2.25, pch = 16, cex = .57, col = blue)
    heading <- if (i < 8L) paste("Origin", z$Origin[1L]) else "Average of the seven paths"
    title(heading, adj = 0, line = .70, col.main = ink, cex.main = .95)
  }

  mtext("Morgan Stanley non-interest income  |  Frozen cycle model", side = 3, outer = TRUE,
        adj = .012, line = 3.18, cex = 1.35, font = 2, col = ink)
  mtext("Seven later training origins  ·  Each origin forecasts nine quarters  ·  Same dollar scale in every panel",
        side = 3, outer = TRUE, adj = .012, line = 1.9, cex = .82, col = muted)
  mtext("FR Y-9C actual", side = 3, outer = TRUE, at = .025, adj = 0, line = .64, col = ink, cex = .82, font = 2)
  mtext("Eight-quarter blend (dashed)", side = 3, outer = TRUE, at = .205, adj = 0, line = .64,
        col = gray, cex = .82, font = 2)
  mtext("Frozen cycle forecast", side = 3, outer = TRUE, at = .47, adj = 0, line = .64,
        col = blue, cex = .82, font = 2)

  n_better <- sum(scores$Frozen_MAPE < scores$Blend_MAPE)
  matches <- sum(sign(scores$Frozen_Q9_minus_Q1_USD_bn) == sign(scores$Actual_Q9_minus_Q1_USD_bn))
  mtext(sprintf("The frozen model lowers nine-quarter MAPE in %d of seven paths and matches the direction from Q1 to Q9 in %d of seven.",
        n_better, matches), side = 1, outer = TRUE, adj = .012, line = 1.86, cex = .81, col = ink)
  mtext("The later origins contributed to model selection. Quarter labels refer to actual target dates, except in the average panel.",
        side = 1, outer = TRUE, adj = .012, line = .55, cex = .78, col = muted)
}
png(file.path(out, "later_training_revenue_paths.png"), width = 2260, height = 1300, res = 165, bg = "white")
tryCatch(draw(forecasts, path_scores), finally = dev.off())
if (interactive()) draw(forecasts, path_scores)
print(path_scores, row.names = FALSE, digits = 4)

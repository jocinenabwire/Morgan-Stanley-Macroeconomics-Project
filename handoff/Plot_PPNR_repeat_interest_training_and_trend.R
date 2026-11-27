# Two presentation figures for the fixed repeat-interest / compact OLS hybrid.
# Run from the project root after the original training and holdout runs.
train_dir <- file.path("results", "ppnr_component_repeat_training")
test_dir <- file.path("results", "ppnr_repeat_interest_holdout")
training <- read.csv(file.path(train_dir, "assembled_model_forecasts.csv"))
complete <- function(x) x[x$Origin <= "2022 Q1", ]
hybrid <- complete(subset(training, Strategy == "Repeat both interest lines + compact non-interest"))
benchmark <- complete(subset(training, Strategy == "Repeat last PPNR"))
test <- subset(read.csv(file.path(test_dir, "forecasts.csv")), Origin == "2024 Q2")
k <- c("Origin", "Target", "Lead")
stopifnot(identical(unname(as.matrix(hybrid[k])), unname(as.matrix(benchmark[k]))),
          identical(hybrid$Actual_PPNR, benchmark$Actual_PPNR), nrow(hybrid) == 180L,
          all(hybrid$Target <= "2024 Q2"), all(hybrid$Actual_PPNR != 0),
          identical(test$Lead, 1:9))
origins <- unique(hybrid$Origin)
late <- origins >= "2020 Q3"
late_rows <- hybrid$Origin %in% origins[late]
stopifnot(length(origins) == 20L, sum(late) == 7L,
          all(hybrid$Forecast_NII == benchmark$Forecast_NII),
          length(unique(test$Forecast_NII)) == 1L)
for (d in list(hybrid, test)) {
  stopifnot(max(abs(with(d, Forecast_NII + Forecast_NIR - Forecast_NIE - Forecast_PPNR))) < 1e-9)
}
mape <- function(f, a) mean(100 * abs(f / a - 1))
per_origin <- data.frame(Origin = origins, Hybrid_MAPE = NA_real_, Repeat_MAPE = NA_real_,
                         Forecast_Change = NA_real_, Actual_Change = NA_real_)
delta <- function(y) y[length(y)] - y[1L]
for (i in seq_along(origins)) {
  rows <- hybrid$Origin == origins[i]
  d <- hybrid[rows, ]
  stopifnot(identical(d$Lead, 1:9))
  per_origin$Hybrid_MAPE[i] <- mape(d$Forecast_PPNR, d$Actual_PPNR)
  per_origin$Repeat_MAPE[i] <- mape(benchmark$Forecast_PPNR[rows], d$Actual_PPNR)
  per_origin$Forecast_Change[i] <- delta(d$Forecast_PPNR)
  per_origin$Actual_Change[i] <- delta(d$Actual_PPNR)
}
train_path <- data.frame(Horizon = 1:9,
  Actual = tapply(hybrid$Actual_PPNR[late_rows], hybrid$Lead[late_rows], mean),
  Hybrid = tapply(hybrid$Forecast_PPNR[late_rows], hybrid$Lead[late_rows], mean),
  Repeat = tapply(benchmark$Forecast_PPNR[late_rows], benchmark$Lead[late_rows], mean))
late_down_forecast <- sum(per_origin$Forecast_Change[late] < 0)
late_down_actual <- sum(per_origin$Actual_Change[late] < 0)
late_wins <- sum(per_origin$Hybrid_MAPE[late] < per_origin$Repeat_MAPE[late])

ink <- "#192D44"
muted <- "#526779"
blue <- "#1574A5"
gray <- "#8695A5"
grid <- "#DFE7EE"
shade <- "#EAF3F9"
legend_items <- c("FR Y-9C actual", "Hybrid", "Repeat last PPNR")
plot_theme <- function() {
  layout(matrix(1:2, 1L), widths = c(1, 1.08))
  par(oma = c(3.7, .6, 4.7, .6), mar = c(4.75, 4.2, 3.15, 1.05), las = 1, yaxs = "i")
}
heading <- function(title, subtitle, first_note, second_note) {
  mtext(title, side = 3, outer = TRUE, adj = .012, line = 2.45, cex = 1.52, font = 2, col = ink)
  mtext(subtitle, side = 3, outer = TRUE, adj = .012, line = .72, cex = .92, col = muted)
  mtext(first_note, side = 1, outer = TRUE, adj = .012, line = 1.70, cex = .85, col = ink)
  mtext(second_note, side = 1, outer = TRUE, adj = .012, line = .46, cex = .77, col = muted)
}
axes <- function(x, xlabels, xlab, ylab, y_ticks = axTicks(2), xcex = .87) {
  axis(2, at = y_ticks, col.axis = muted, col.ticks = grid, cex.axis = .85, lwd = 0)
  axis(1, at = x, labels = xlabels, tick = FALSE, col.axis = muted, cex.axis = xcex)
  mtext(ylab, side = 2, line = 2.75, las = 0, cex = .85, col = muted)
  mtext(xlab, side = 1, line = 2.3, cex = .83, col = muted)
}
path_line <- function(x, y, color, dashed = FALSE) {
  lines(x, y, col = color, type = if (dashed) "l" else "o", pch = 16,
        cex = .68, lwd = 2.65, lty = if (dashed) 2L else 1L)
}
plot_training <- function() {
  plot_theme()
  x <- train_path$Horizon
  plot(x, train_path$Actual, type = "n", ylim = c(2.75, 5.45), axes = FALSE,
       bty = "n", xlab = "", ylab = "")
  abline(h = axTicks(2), col = grid)
  path_line(x, train_path$Repeat, gray, TRUE)
  path_line(x, train_path$Actual, ink)
  path_line(x, train_path$Hybrid, blue)
  axes(x, x, "Quarters ahead", "PPNR (USD billions)")
  title("Average dollar path across seven later origins", adj = 0, line = .85, col.main = ink)
  legend("topleft", legend_items, col = c(ink, blue, gray), lwd = 2.5, lty = c(1, 1, 2),
         bty = "n", cex = .82, ncol = 3L, text.col = ink)

  x <- seq_along(origins)
  plot(x, per_origin$Hybrid_MAPE, type = "n", ylim = c(0, 56), axes = FALSE,
       bty = "n", xlab = "", ylab = "")
  bounds <- par("usr")
  rect(min(x[late]) - .5, bounds[3L], bounds[2L], bounds[4L], col = shade, border = NA)
  abline(h = axTicks(2), col = grid)
  path_line(x, per_origin$Repeat_MAPE, gray, TRUE)
  points(x, per_origin$Repeat_MAPE, pch = 16, col = gray, cex = .68)
  path_line(x, per_origin$Hybrid_MAPE, blue)
  ticks <- c(1, 4, 7, 10, 14, 17, 20)
  axes(ticks, origins[ticks], "Forecast origin", "Nine-quarter PPNR MAPE (%)", xcex = .83)
  title("Nine-quarter MAPE at each training origin", adj = 0, line = .85, col.main = ink)
  legend("topleft", legend_items[2:3], col = c(blue, gray), lwd = 2.5, lty = c(1, 2),
         bty = "n", cex = .82, ncol = 2L, text.col = ink)

  heading("The hybrid already forecast a decline in late training",
    "Same specification as the holdout  ·  Repeat the two interest lines  ·  Forecast non-interest income and expense",
    sprintf("Later training origins: hybrid PPNR fell from Q1 to Q9 in %d/7 paths, and actual PPNR fell in %d/7. The hybrid beat repeat-last in %d/7.",
      late_down_forecast, late_down_actual, late_wins),
    "The right panel scores each origin separately. The shaded band marks the seven later origins used in the left panel.")
}
plot_test_components <- function() {
  plot_theme()
  x <- test$Lead
  path_limits <- range(c(test$Forecast_NIR, test$Forecast_NIE, test$Actual_NIR, test$Actual_NIE))
  path_limits <- c(floor(path_limits[1L] - .15), ceiling(path_limits[2L] + .55))
  panels <- c(NIR = "Non-interest income", NIE = "Non-interest expense")
  for (name in names(panels)) {
    actual <- test[[paste0("Actual_", name)]]
    forecast <- test[[paste0("Forecast_", name)]]
    plot(x, actual, type = "n", ylim = path_limits, axes = FALSE,
         bty = "n", xlab = "", ylab = "")
    abline(h = axTicks(2), col = grid)
    path_line(x, actual, ink)
    path_line(x, forecast, blue)
    ticks <- c(1, 3, 5, 7, 9)
    axes(ticks, test$Target[ticks], "Target quarter", "USD billions")
    title(panels[[name]], adj = 0, line = .85, col.main = ink)
    legend("topleft", legend_items[1:2], col = c(ink, blue), lwd = 2.5,
           bty = "n", cex = .84, ncol = 2L, text.col = ink)
  }
  heading("The holdout missed the rise in non-interest income",
    "Nine-quarter forecast from 2024 Q2  ·  The two panels use the same dollar scale",
    sprintf("From Q1 to Q9, forecast income slipped $%.2fbn and expense rose $%.2fbn. With flat net interest income, forecast PPNR fell $%.2fbn.",
      -delta(test$Forecast_NIR), delta(test$Forecast_NIE), -delta(test$Forecast_PPNR)),
    sprintf("Actual non-interest income rose $%.2fbn, outpacing the $%.2fbn rise in expense. Actual net interest income also rose $%.2fbn.",
      delta(test$Actual_NIR), delta(test$Actual_NIE), delta(test$Actual_NII)))
}
draw <- function(name, plot) {
  png(file.path(test_dir, name), width = 2100, height = 940, res = 158, bg = "white")
  on.exit(dev.off())
  plot()
}
draw("training_hybrid_paths_and_mape.png", plot_training)
draw("holdout_why_hybrid_fell.png", plot_test_components)
if (interactive()) {
  plot_training()
  plot_test_components()
}
print(per_origin)

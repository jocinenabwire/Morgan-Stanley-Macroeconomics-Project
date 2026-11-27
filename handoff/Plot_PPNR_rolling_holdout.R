# Run from the project root after Run_PPNR_rolling_holdout.R.
directory <- file.path("results", "ppnr_rolling_holdout")
forecasts <- read.csv(file.path(directory, "all_forecasts.csv"))
scores <- read.csv(file.path(directory, "horizon_scores.csv"))
benchmark <- "Last observed PPNR"
lead_model <- "Anchored NII + trailing four"
split_model <- "Anchored NII + split"
ink <- "#253448"
muted <- "#58687A"
soft <- "#E4EAF0"
colors <- c("#202D3B", "#66788E", "#176D9A", "#B4582C")

plot_holdout <- function() {
  old <- par(mfrow = c(1L, 2L), mar = c(4.8, 4.1, 3, 1.4), oma = c(2.8, .6, 3.2, .5))
  on.exit(par(old))
  from_cutoff <- subset(forecasts, Origin == "2024 Q2")
  get_path <- function(name) from_cutoff[from_cutoff$Model == name, ]
  main <- get_path(lead_model)
  last <- get_path(benchmark)
  x <- seq_len(nrow(main))
  plot(x, main$Actual_PPNR, type = "n", ylim = c(2.8, 8.2),
       xlab = "", ylab = "", xaxt = "n", bty = "n", las = 1, col.axis = muted)
  abline(h = axTicks(2), col = soft)
  axis(1, at = c(1, 3, 5, 7, 9), labels = main$Target[c(1, 3, 5, 7, 9)],
       tick = FALSE, col.axis = muted, cex.axis = .8)
  lines(x, main$Actual_PPNR, type = "o", col = colors[1L], pch = 16, lwd = 2.2, cex = .6)
  lines(x, last$Forecast_PPNR, col = colors[2L], lty = 2, lwd = 2.3)
  lines(x, main$Forecast_PPNR, col = colors[3L], lwd = 2.5)
  legend("topleft", legend = c("Y-9C actual", benchmark, "Four-quarter averages + anchored NII"),
         col = colors[1:3], lwd = 2.3, lty = c(1, 2, 1), bty = "n",
         text.col = ink, cex = .76)
  title("One nine-quarter forecast from 2024 Q2", adj = 0, line = .85, col.main = ink)
  mtext("PPNR (USD billions)", side = 2, line = 2.55, cex = .86, col = muted)

  holdings <- subset(scores, Series == "PPNR")
  paths <- lapply(c(benchmark, lead_model, split_model), function(name) {
    z <- holdings[holdings$Model == name, ]
    z[order(z$Horizon), ]
  })
  h <- paths[[1L]]$Horizon
  n <- paths[[1L]]$Origins
  plot(h, paths[[1L]]$MAPE, type = "n", ylim = c(10, 42), xaxt = "n",
       xlab = "", ylab = "", bty = "n", las = 1, col.axis = muted)
  abline(h = axTicks(2), col = soft)
  abline(h = 25, col = "#B3A093", lty = 3)
  axis(1, at = h, labels = sprintf("%dQ\n(n=%d)", h, n), tick = FALSE, cex.axis = .79, col.axis = muted)
  for (i in seq_along(paths)) {
    lines(h, paths[[i]]$MAPE, type = "o", col = colors[i + 1L], pch = c(16, 16, 1)[i],
          lty = c(2, 1, 1)[i], lwd = 2.2, cex = .63)
  }
  legend("topleft", legend = c(benchmark, "Four-quarter averages + anchored NII", "Split non-interest + anchored NII"),
         col = colors[2:4], lwd = 2.3, lty = c(2, 1, 1), bty = "n",
         text.col = ink, cex = .76)
  title("Rolling test by complete forecast length", adj = 0, line = .85, col.main = ink)
  mtext("PPNR MAPE (%)", side = 2, line = 2.55, cex = .86, col = muted)
  mtext("Morgan Stanley  |  2024 Q3–2026 Q3 holdout", side = 3, outer = TRUE,
        adj = .015, line = .7, cex = 1.25, font = 2, col = ink)
  mtext("n counts forecast origins. Evaluation quarters overlap across the shorter forecasts. Dotted line marks the 25% target.",
        side = 1, outer = TRUE, adj = .015, line = .6, cex = .8, col = muted)
}
write_plot <- function() {
  png(file.path(directory, "holdout_forecast_comparison.png"), width = 1500, height = 675, res = 136, bg = "white")
  on.exit(dev.off())
  plot_holdout()
}
write_plot()
if (interactive()) plot_holdout()

# Run after Run_PPNR_vintage_rates_noninterest.R from the project root.
folder <- file.path("results", "ppnr_vintage_rates_noninterest")
rates <- read.csv(file.path(folder, "rate_path_predictions.csv"))
noninterest <- read.csv(file.path(folder, "noninterest_predictions.csv"))
scenario <- read.csv(file.path(folder, "scenario_noninterest_paths.csv"))
ink <- "#202C3D"
gray <- "#556476"
colors <- c("#505B68", "#2167A3", "#B85E31")
mape <- function(x, estimate, actual) {
  tapply(100 * abs(x[[estimate]] - x[[actual]]) / abs(x[[actual]]), x$Horizon, mean)
}
panel <- function(y, xlabels, title, ylabel, labels, guide = NULL, limits = NULL) {
  x <- seq_along(xlabels)
  plot(x, y[[1L]], type = "n", ylim = if (is.null(limits)) range(c(0, unlist(y), guide)) else limits, xaxt = "n", bty = "n",
       xlab = "", ylab = "", las = 1, col.axis = gray, cex.axis = .82)
  abline(h = axTicks(2), col = "#E4EAF0")
  if (!is.null(guide)) abline(h = guide, lty = 2, col = "#8190A2")
  axis(1, at = x, labels = xlabels, tick = FALSE, col.axis = gray, cex.axis = .77)
  title(title, adj = 0, line = .7, col.main = ink, cex.main = .96)
  mtext(ylabel, side = 2, line = 2.4, col = gray, cex = .80)
  for (i in seq_along(y)) lines(x, y[[i]], type = "o", pch = 16, cex = .60, lwd = 2.4, col = colors[i])
  legend("topleft", legend = labels, lwd = 2.4, pch = 16, pt.cex = .60, col = colors,
         bty = "n", cex = .74, text.col = ink)
}
save_figure <- function(name, draw) {
  png(file.path(folder, name), width = 1460L, height = 665L, res = 135, bg = "white")
  on.exit(dev.off())
  draw()
}
plot_training <- function() {
  old <- par(mfrow = c(1, 2), mar = c(3.4, 4.2, 2.8, 1.3), oma = c(3, .6, 3, .4))
  on.exit(par(old))
  methods <- c("Flat", "Anchored", "SPF quarterly + anchored tail")
  errors <- lapply(methods, function(m) {
    z <- rates[rates$Method == m, ]
    tapply(abs(z$Short - z$Actual_Short), z$Horizon, mean)
  })
  panel(errors, 1:9, "Short-rate forecast accuracy", "Mean absolute error (pp)",
        c("Flat", "Anchored", "SPF horizons 1–4 + anchored tail"))
  z <- subset(noninterest, Method == "Projected market")
  reference <- z[z$Model == "Trailing four mean", ]
  fitted <- lapply(c("Previous compact, half change", "Trailing four mean"),
                   function(m) mape(z[z$Model == m, ], "PPNR", "Actual_PPNR"))
  panel(c(list(mape(reference, "Last_PPNR", "Actual_PPNR")), fitted), 1:9,
        "PPNR after changing the non-interest block", "PPNR MAPE (%)",
        c("Last observed PPNR", "Previous compact model", "Four-quarter non-interest average"),
        guide = 25)
  mtext("Morgan Stanley  |  Training forecast comparison", side = 3, outer = TRUE,
        adj = .015, line = .7, cex = 1.25, font = 2, col = ink)
  mtext("Forecast horizon in quarters. The two fitted PPNR models share the same anchored net-interest path.",
        side = 1, outer = TRUE, adj = .015, line = .65, cex = .82, col = gray)
}
plot_stress <- function() {
  old <- par(mfrow = c(1, 2), mar = c(3.5, 4.2, 2.8, 1.3), oma = c(3, .6, 3, .4))
  on.exit(par(old))
  for (label in c("Fed baseline", "Severely adverse")) {
    s <- scenario[scenario$Scenario == label, ]
    paths <- list(cumsum(s$Rate_Margin_PPNR), cumsum(s$Split_PPNR))
    panel(paths, s$Quarter, label, "Cumulative PPNR (USD bn)",
          c("Previous compact model", "Separate trading, fees and compensation"), limits = c(0, 34))
  }
  mtext("Morgan Stanley  |  Fed 2025 PPNR scenario sensitivity", side = 3, outer = TRUE,
        adj = .015, line = .7, cex = 1.25, font = 2, col = ink)
  mtext("The interest block is identical across models. Only the non-interest equations change.",
        side = 1, outer = TRUE, adj = .015, line = .65, cex = .82, col = gray)
}
save_figure("training_rates_and_ppnr.png", plot_training)
save_figure("scenario_noninterest_comparison.png", plot_stress)
if (interactive()) {
  plot_training()
  plot_stress()
}

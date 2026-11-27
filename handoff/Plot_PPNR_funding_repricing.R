# Source from the project root after Run_PPNR_funding_repricing.R.
outdir <- file.path("results", "ppnr_funding_repricing")
forecasts <- read.csv(file.path(outdir, "predictions.csv"))
regimes <- read.csv(file.path(outdir, "rate_regimes.csv"))
models <- c("Last observed PPNR", "Rate-responsive NII + half noninterest")
colors <- c("#485363", "#1868A7")
ink <- "#1C2A3D"
muted <- "#526171"

plot_regimes <- function() {
  original <- par(mfrow = c(2, 2), mar = c(3.4, 4, 2.6, 1.1),
                  oma = c(3, .6, 4, .6))
  on.exit(par(original))
  for (group in c("Known_Regime", "Realized_Regime")) {
    for (direction in c("Rising", "Falling")) {
      origins <- regimes$Origin[regimes[[group]] == direction]
      z <- forecasts[forecasts$Macro_Method == "Anchored" &
                      forecasts$Origin %in% origins & forecasts$Model %in% models, ]
      mape <- lapply(models, function(m) {
        path <- z[z$Model == m, ]
        tapply(with(path, 100 * abs(Forecast_PPNR - Actual_PPNR) / abs(Actual_PPNR)),
               path$Horizon, mean)
      })
      label <- if (group == "Known_Regime") "at origin" else "over next 9 quarters"
      title <- sprintf("%s rates %s (%s origins)", direction, label, length(origins))
      plot(1:9, mape[[1]], type = "n", ylim = c(0, 50), xaxt = "n", xlab = "", ylab = "",
           bty = "n", las = 1, col.axis = muted, cex.axis = .85)
      abline(h = axTicks(2), col = "#E6EBF0")
      abline(h = 25, lty = 2, col = "#8794A4")
      axis(1, at = 1:9, tick = FALSE, col.axis = muted, cex.axis = .85)
      mtext("PPNR MAPE (%)", side = 2, line = 2.6, col = muted, cex = .78)
      title(main = title, adj = 0, line = .65, col.main = ink, cex.main = .96)
      for (i in seq_along(mape)) {
        stopifnot(length(mape[[i]]) == 9, all(is.finite(mape[[i]])),
                  max(mape[[i]]) <= 50)
        lines(1:9, mape[[i]], type = "o", col = colors[i], lwd = 2.4, pch = 16, cex = .65)
      }
      if (group == "Known_Regime" && direction == "Rising") {
        legend("topleft", legend = c("Last observed PPNR", "Rate-responsive net interest income"),
               col = colors, pch = 16, lwd = 2.4, pt.cex = .65, bty = "n", cex = .73,
               text.col = ink)
      }
    }
  }
  mtext("Morgan Stanley  |  PPNR forecast errors by rate regime", side = 3,
        outer = TRUE, line = 1.35, adj = .016, font = 2, cex = 1.35, col = ink)
  mtext("Training only. Dashed line marks the 25% target. Realized rates classify origins in the bottom row.",
        side = 1, outer = TRUE, line = .7, adj = .016, cex = .8, col = muted)
  mtext("Quarters ahead", side = 1, outer = TRUE, line = -.4, col = muted, cex = .84)
}

save_plot <- function() {
  png(file.path(outdir, "ppnr_rate_regimes.png"), width = 1500, height = 1030, res = 140, bg = "white")
  on.exit(dev.off())
  plot_regimes()
}

save_plot()
if (interactive()) plot_regimes()

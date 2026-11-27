# Source in RStudio after Run_PPNR_net_interest_repair_training.R.
folder <- file.path("results", "ppnr_net_interest_repair")
p <- read.csv(file.path(folder, "forecasts_and_component_errors.csv"))
late <- subset(p, Origin >= "2020 Q3" & Origin <= "2022 Q1" & Model == "Original direct NII + compact")
by_lead <- function(column) tapply(late[[column]], late$Lead, mean)
ink <- "#213348"
muted <- "#596A7C"
gray <- "#7D8999"
blue <- "#166C9C"
red <- "#A34E33"
green <- "#267D66"
draw <- function() {
  old <- par(mfrow = c(1L, 2L), mar = c(4.1, 4.2, 3, 1.4), oma = c(2.8, .55, 3.4, .55))
  on.exit(par(old))
  box <- function(limits, name, axis_title) {
    plot(1:9, rep(NA_real_, 9L), type = "n", ylim = limits, xaxt = "n",
         xlab = "", ylab = "", bty = "n", las = 1, col.axis = muted, cex.axis = .83)
    abline(h = axTicks(2), col = "#E3E9EF")
    axis(1, at = 1:9, tick = FALSE, col.axis = muted, cex.axis = .84)
    mtext("Quarters ahead", side = 1, line = 2.15, col = muted, cex = .85)
    mtext(axis_title, side = 2, line = 2.65, col = muted, cex = .81)
    title(main = name, adj = 0, line = .8, col.main = ink)
  }
  box(c(1.8, 3.14), "Net interest income forecast vs. actual", "Average USD billions")
  last <- subset(p, Origin >= "2020 Q3" & Origin <= "2022 Q1" & Model == "Repeat last PPNR")
  paths <- list(by_lead("Actual_NII"), tapply(last$Forecast_NII, last$Lead, mean), by_lead("Forecast_NII"))
  for (i in seq_along(paths)) lines(1:9, paths[[i]], type = "o", col = c(ink, gray, blue)[i],
                                    pch = 16, cex = .52, lwd = 2.4, lty = c(1, 2, 1)[i])
  legend("topleft", legend = c("Y-9C actual", "Repeat last NII", "Direct NII + rates"),
         col = c(ink, gray, blue), lty = c(1, 2, 1), lwd = 2.4, horiz = TRUE, bty = "n", cex = .76)

  box(c(-.9, 1.65), "How component errors combine", "Mean forecast minus actual (USD bn)")
  abline(h = 0, col = gray, lty = 3)
  legs <- list(by_lead("Error_NII"), by_lead("Error_NIR"), -by_lead("Error_NIE"), by_lead("Error_PPNR"))
  for (i in seq_along(legs)) lines(1:9, legs[[i]], type = "o", col = c(blue, green, red, ink)[i],
                                    pch = c(16, 16, 16, 1)[i], cex = .56, lwd = 2.25,
                                    lty = c(1, 1, 1, 2)[i])
  legend("topleft", legend = c("Net interest", "Non-interest income", "Less non-interest expense", "Total PPNR"),
         col = c(blue, green, red, ink), lty = c(1, 1, 1, 2), lwd = 2.25, ncol = 2, bty = "n", cex = .75)
  mtext("Morgan Stanley  |  Why the PPNR error improved while net interest got worse", side = 3,
        outer = TRUE, adj = .015, line = .7, cex = 1.23, font = 2, col = ink)
  mtext("Seven later training origins, 2020 Q3–2022 Q1. The right panel uses the original direct model.",
        side = 1, outer = TRUE, adj = .015, line = .52, cex = .82, col = muted)
}
save_figure <- function() {
  png(file.path(folder, "net_interest_and_error_offsets.png"), width = 1490, height = 665, res = 133, bg = "white")
  on.exit(dev.off())
  draw()
}
save_figure()
if (interactive()) draw()

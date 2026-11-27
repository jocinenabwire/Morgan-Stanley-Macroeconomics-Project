# Show incremental GDP forecast performance across the complete training grid.
out <- file.path("results", "ppnr_frozen_nir_gdp_gap")
scores <- read.csv(file.path(out, "scores_by_origin.csv"))
forecasts <- read.csv(file.path(out, "forecasts.csv"))
model <- "2% trend gap year-on-year change"
base <- "Frozen cycle model"
actual_legend <- "FR Y-9C actual"
ink <- "#192C43"
blue <- "#2479A6"
gray <- "#8997A8"
rust <- "#AD6244"
grid <- "#DEE8EF"
muted <- "#566C80"
bar <- function() {
  old <- par(mfrow = c(1, 2), oma = c(4.25, .5, 4.5, .5),
             mar = c(4.8, 4.25, 3.1, 1.2), las = 1)
  on.exit(par(old))
  bench <- subset(scores, GDP_Path == "Projected" & Model == base)
  challenger <- subset(scores, GDP_Path == "Projected" & Model == model)
  stopifnot(identical(bench$Origin, challenger$Origin), nrow(bench) == 20L)
  x <- seq_len(nrow(bench))
  diff <- challenger$APE - bench$APE
  plot(x, diff, type = "n", ylim = range(pretty(c(diff, 0))), axes = FALSE, xlab = "", ylab = "")
  abline(h = axTicks(2), col = grid)
  rect(x - .34, 0, x + .34, diff, col = ifelse(diff < 0, blue, rust), border = NA)
  abline(h = 0, col = "#79889A", lwd = 1.5)
  ticks <- c(1, 4, 7, 10, 13, 16, 20)
  axis(1, at = ticks, labels = bench$Origin[ticks], lwd = 0, cex.axis = .76, col.axis = muted)
  axis(2, lwd = 0, cex.axis = .8, col.axis = muted)
  title("Change in nine-quarter MAPE by origin", adj = 0, line = .95, col.main = ink)
  mtext("Forecast origin", side = 1, line = 2.45, cex = .84, col = muted)
  mtext("Percentage points vs. frozen model", side = 2, line = 2.65, cex = .82, col = muted, las = 0)
  legend("topleft", c("Lower error", "Higher error"), fill = c(blue, rust), border = NA,
         ncol = 2, cex = .79, bty = "n", text.col = ink)

  d <- subset(forecasts, Origin == "2022 Q1" & GDP_Path == "Projected" & Model == base)
  f <- subset(forecasts, Origin == "2022 Q1" & GDP_Path == "Projected" & Model == model)
  stopifnot(identical(d$Target, f$Target))
  plot(d$Lead, d$Actual_USD_bn, type = "n", axes = FALSE, ylim = c(9.65, 13.5),
       xlab = "", ylab = "", bty = "n")
  abline(h = axTicks(2), col = grid)
  lines(d$Lead, d$Actual_USD_bn, type = "o", pch = 16, col = ink, lwd = 2.4, cex = .61)
  lines(d$Lead, d$Forecast_USD_bn, lty = 2, col = gray, lwd = 2.45)
  lines(f$Lead, f$Forecast_USD_bn, type = "o", pch = 16, col = blue, lwd = 2.4, cex = .61)
  selected <- c(1, 3, 5, 7, 9)
  axis(1, at = d$Lead[selected], labels = d$Target[selected], lwd = 0, cex.axis = .81, col.axis = muted)
  axis(2, lwd = 0, cex.axis = .8, col.axis = muted)
  title("What the model saw from 2022 Q1", adj = 0, line = .95, col.main = ink)
  mtext("Forecast target quarter", side = 1, line = 2.45, cex = .84, col = muted)
  mtext("Non-interest income (USD bn)", side = 2, line = 2.65, cex = .82, col = muted, las = 0)
  legend("topleft", c(actual_legend, base, "With GDP gap change"), col = c(ink, gray, blue),
         lty = c(1, 2, 1), lwd = 2.2, cex = .76, ncol = 3, bty = "n", text.col = ink)

  mtext("The change in the GDP gap helps across the full training sample", 3, outer = TRUE,
        adj = .012, line = 2.4, font = 2, cex = 1.38, col = ink)
  mtext("Morgan Stanley non-interest income  ·  Nine-quarter forecasts at all 20 training origins",
        3, outer = TRUE, adj = .012, line = .78, cex = .87, col = muted)
  mtext(sprintf("The GDP version beat the frozen forecast at %d of 20 origins. It still missed the 2022 revenue drop from the 2022 Q1 origin.", sum(diff < 0)),
        1, outer = TRUE, adj = .012, line = 1.65, cex = .79, col = ink)
  mtext("The GDP version adds the year-on-year change in real GDP's gap from a 2% growth trend. The full training sample was used to compare variants.",
        1, outer = TRUE, adj = .012, line = .48, cex = .76, col = muted)
}
png(file.path(out, "gdp_gap_full_training.png"), width = 2130, height = 930, res = 155, bg = "white")
tryCatch(bar(), finally = dev.off())
if (interactive()) bar()

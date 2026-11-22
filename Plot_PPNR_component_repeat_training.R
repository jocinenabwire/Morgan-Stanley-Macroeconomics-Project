# Run after Run_PPNR_component_repeat_training.R from the project root.
folder <- file.path("results", "ppnr_component_repeat_training")
components <- read.csv(file.path(folder, "component_repeat_comparison.csv"))
paths <- read.csv(file.path(folder, "assembled_ppnr_by_horizon.csv"))
ink <- "#233348"
muted <- "#54667A"
gray <- "#738194"
blue <- "#196D9C"
orange <- "#A95937"
green <- "#2D7864"
draw <- function() {
  old <- par(mfrow = c(1L, 2L), mar = c(4.5, 4.2, 3, 1.4), oma = c(2.6, .55, 3.4, .55))
  on.exit(par(old))
  chosen <- c("II", "IE", "NIR", "NIE", "NII")
  x <- subset(components, Scope == "Late seven, H1–9" & Model == "Direct NII macro + compact")
  x <- x[match(chosen, x$Component), ]
  percent <- 100 * x$Model_MAPE / x$Last_MAPE
  index <- seq_along(percent)
  plot(index, percent, type = "n", ylim = c(0, 245), xaxt = "n", xlab = "", ylab = "",
       las = 1, bty = "n", col.axis = muted, cex.axis = .84)
  abline(h = axTicks(2), col = "#E4EAF0")
  abline(h = 100, col = gray, lty = 2L, lwd = 1.4)
  rect(index - .29, 0, index + .29, percent, col = ifelse(percent < 100, blue, orange), border = NA)
  text(index, ifelse(percent < 100, percent - 8, percent + 8), sprintf("%.0f%%", percent),
       col = ifelse(percent < 100, "white", ink), cex = .78)
  axis(1, at = index, labels = c("Interest\nincome", "Interest\nexpense", "Non-interest\nincome",
                                "Non-interest\nexpense", "Net interest\nincome"),
       tick = FALSE, col.axis = muted, cex.axis = .76)
  title("Component errors vs. repeating last", adj = 0, line = .8, col.main = ink)
  mtext("Model MAPE as % of repeat-last MAPE", side = 2, line = 2.6, cex = .76, col = muted)
  mtext("100% means the two methods have equal MAPE.", side = 1, line = 3.2, cex = .72, col = muted)

  ids <- c("Repeat last PPNR", "Repeat both interest lines + compact non-interest",
           "Direct NII macro + compact origin-selected mix")
  forecast <- lapply(ids, function(label) {
    d <- paths[paths$Strategy == label, ]
    d$MAPE[order(d$Lead)]
  })
  plot(1:9, forecast[[1L]], type = "n", ylim = c(0, 61), xaxt = "n", xlab = "", ylab = "",
       las = 1, bty = "n", col.axis = muted, cex.axis = .84)
  abline(h = axTicks(2), col = "#E4EAF0")
  abline(h = 25, col = gray, lty = 3L)
  axis(1, at = 1:9, tick = FALSE, col.axis = muted, cex.axis = .84)
  colors <- c(gray, blue, green)
  for (i in seq_along(forecast)) {
    lines(1:9, forecast[[i]], type = "o", lwd = 2.3, cex = .55,
          pch = 16, col = colors[i], lty = c(2, 1, 1)[i])
  }
  legend("topleft", legend = c("Repeat last PPNR", "Fixed mix: repeat interest, model non-interest",
                              "Origin-selected mix"),
         col = colors, lty = c(2, 1, 1), lwd = 2.3, bty = "n", cex = .77, text.col = ink)
  title("PPNR MAPE by forecast horizon", adj = 0, line = .8, col.main = ink)
  mtext("PPNR MAPE (%)", side = 2, line = 2.55, cex = .83, col = muted)
  mtext("Quarters ahead", side = 1, line = 2, cex = .82, col = muted)
  mtext("Morgan Stanley  |  Which components are worth forecasting?", side = 3, outer = TRUE,
        adj = .015, line = .72, cex = 1.25, font = 2, col = ink)
  mtext("Seven later training origins. The fixed mix was evaluated on the same later dates used to choose it.",
        side = 1, outer = TRUE, adj = .015, line = .52, cex = .82, col = muted)
}
save_figure <- function() {
  png(file.path(folder, "repeat_last_component_test.png"), width = 1490, height = 670, res = 133, bg = "white")
  on.exit(dev.off())
  draw()
}
save_figure()
if (interactive()) draw()

# Source in RStudio after the 2026 net interest diagnostics.
folder <- file.path("results", "ppnr_fed_2026_net_interest")
gross <- read.csv(file.path(folder, "interest_totals.csv"))
scale <- read.csv(file.path(folder, "scale_vs_margin_gap.csv"))
ink <- "#253447"
muted <- "#58687A"
blue <- "#176A9A"
orange <- "#B4572C"

draw <- function() {
  old <- par(mfrow = c(1L, 2L), mar = c(4, 4.1, 3, 1.3), oma = c(3, .6, 3.1, .5))
  on.exit(par(old))
  parts <- gross[gross$Component %in% c("Gross_II", "Gross_IE", "Net_II"), ]
  amounts <- t(as.matrix(parts[c("Baseline", "Adverse")]))
  centers <- barplot(amounts, beside = TRUE, plot = FALSE)
  plot(NA_real_, xlim = c(0.4, max(centers) + .8), ylim = c(0, 128),
       xaxt = "n", xlab = "", ylab = "", bty = "n", las = 1, col.axis = muted, cex.axis = .85)
  abline(h = axTicks(2), col = "#E4EAF0")
  rect(centers - .35, 0, centers + .35, amounts, col = c(blue, orange), border = NA)
  text(centers, amounts + 3.7, formatC(amounts, format = "f", digits = 1L),
       cex = .83, col = ink)
  axis(1, at = colMeans(centers), labels = c("Interest income", "Interest expense", "Net interest income"),
       tick = FALSE, col.axis = muted, cex.axis = .79)
  legend("topright", legend = c("Baseline", "Severely adverse"), fill = c(blue, orange),
         border = NA, bty = "n", text.col = ink, cex = .80, horiz = TRUE)
  mtext("USD billions", side = 2, line = 2.5, col = muted, cex = .83)
  title("Our nine-quarter interest projections", adj = 0, line = .8, col.main = ink)

  amount <- c(scale$Our_NII, scale$Scale_Effect, scale$Remaining_Gap, scale$Fed_NII)
  top <- c(scale$Our_NII, scale$NII_at_Fed_Scale, scale$Fed_NII, scale$Fed_NII)
  bottom <- top - amount
  plot(NA_real_, xlim = c(.45, 4.55), ylim = c(0, 50.5), xaxt = "n", xlab = "",
       ylab = "", bty = "n", las = 1, col.axis = muted, cex.axis = .85)
  abline(h = axTicks(2), col = "#E4EAF0")
  segments(1:3 + .33, top[1:3], 2:4 - .33, top[1:3], col = "#95A2B1", lty = 2L)
  rect(1:4 - .33, bottom, 1:4 + .33, top,
       col = c(orange, "#5488A3", "#D3DDE7", blue), border = NA)
  text(1:4, top + 2.05, c(sprintf("%.1f", amount[1L]), sprintf("+%.1f", amount[2:3]),
       sprintf("%.1f", amount[4L])), cex = .86, col = ink)
  axis(1, at = 1:4, labels = c("Our stress NII", "Asset scale", "Remaining gap", "Fed stress NII"),
       tick = FALSE, col.axis = muted, cex.axis = .79)
  mtext("USD billions", side = 2, line = 2.5, col = muted, cex = .83)
  title("How much does asset scale explain?", adj = 0, line = .8, col.main = ink)
  mtext("Morgan Stanley  |  Net interest income in the 2026 stress test", side = 3, outer = TRUE,
        line = .7, adj = .015, font = 2, cex = 1.25, col = ink)
  mtext("2026 Q1–2028 Q1 totals. The asset-scale check uses the Fed's projected average and our unchanged margin.",
        side = 1, outer = TRUE, line = .65, adj = .015, cex = .82, col = muted)
}

save_figure <- function() {
  png(file.path(folder, "interest_gap.png"), width = 1480L, height = 650L, res = 133, bg = "white")
  on.exit(dev.off())
  draw()
}
save_figure()
if (interactive()) draw()

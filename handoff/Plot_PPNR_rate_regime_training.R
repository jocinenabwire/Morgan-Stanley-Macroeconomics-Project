# Source in RStudio after running the training-only rate regime analysis.
folder <- file.path("results", "ppnr_rate_regime_training")
policy <- read.csv(file.path(folder, "quarterly_fed_funds.csv"))
scores <- read.csv(file.path(folder, "scores.csv"))
ink <- "#223247"
muted <- "#5B6B7D"
colors <- c("#677789", "#167196", "#A45B39")

draw <- function() {
  old <- par(mfrow = c(1L, 2L), mar = c(4.6, 4.1, 3, 1.3), oma = c(2.6, .55, 3.2, .55))
  on.exit(par(old))
  p <- subset(policy, Quarter >= "2019 Q1")
  x <- seq_len(nrow(p))
  plot(x, p$Fed_Funds, type = "n", ylim = c(0, 5.8), xlab = "", ylab = "",
       xaxt = "n", bty = "n", las = 1, col.axis = muted, cex.axis = .84)
  first <- match("2022 Q2", p$Quarter)
  last <- match("2023 Q1", p$Quarter)
  rect(first - .42, 0, last + .42, 5.8, col = "#EDF4F8", border = NA)
  abline(h = axTicks(2), col = "#E3E9EF")
  lines(x, p$Fed_Funds, lwd = 2.45, col = colors[2L])
  points(x[first:last], p$Fed_Funds[first:last], col = colors[2L], pch = 16, cex = .63)
  ticks <- c(1, 5, 9, 13, 17, 22)
  axis(1, at = ticks, labels = p$Quarter[ticks], tick = FALSE, col.axis = muted, cex.axis = .75)
  title("Where the rate moves occurred", adj = 0, line = .8, col.main = ink)
  mtext("Effective federal funds rate (%)", side = 2, line = 2.5, col = muted, cex = .8)
  text(first - .7, 5.53, "Quarterly average rose ≥50 bp", pos = 2, cex = .78, col = ink)

  ids <- c("Repeat last PPNR", "Direct NII macro + compact", "Focused mix frozen early")
  scopes <- c("Late seven, H1–9", "Late seven, H7–9", "Later hike-era origins, H1–4")
  z <- subset(scores, Series == "PPNR" & Scope %in% scopes & Model %in% ids)
  values <- xtabs(MAPE ~ Model + Scope, z)[ids, scopes]
  centers <- barplot(values, beside = TRUE, plot = FALSE)
  plot(NA_real_, xlim = c(.4, max(centers) + .8), ylim = c(0, 57), xlab = "", ylab = "",
       xaxt = "n", bty = "n", las = 1, col.axis = muted, cex.axis = .84)
  abline(h = axTicks(2), col = "#E3E9EF")
  rect(centers - .31, 0, centers + .31, values, col = colors, border = NA)
  text(centers, values + 1.75, formatC(values, format = "f", digits = 1L), cex = .68, col = ink)
  axis(1, at = colMeans(centers), labels = c("Full 9Q\n7 origins", "Quarters 7–9\n7 origins",
       "During hikes, 4Q\n5 origins"), tick = FALSE, col.axis = muted, cex.axis = .8)
  legend("topleft", legend = c("Last PPNR", "Direct NII + macro",
       "Early-frozen mix"), fill = colors, border = NA, horiz = TRUE, bty = "n", cex = .70, text.col = ink)
  title("PPNR errors in the later training period", adj = 0, line = .8, col.main = ink)
  mtext("PPNR MAPE (%)", side = 2, line = 2.5, col = muted, cex = .8)
  mtext("Morgan Stanley  |  Forecasts through the rate-hike cycle", side = 3, outer = TRUE,
        line = .68, adj = .015, font = 2, cex = 1.25, col = ink)
  mtext("Training through 2024 Q2. Realized federal funds rates identify evaluation periods. Forecasts use origin-time inputs.",
        side = 1, outer = TRUE, line = .55, adj = .015, cex = .81, col = muted)
}
save_figure <- function() {
  png(file.path(folder, "late_training_rate_cycle.png"), width = 1490, height = 660, res = 133, bg = "white")
  on.exit(dev.off())
  draw()
}
save_figure()
if (interactive()) draw()

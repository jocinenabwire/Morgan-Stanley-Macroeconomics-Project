# Run from the project root after run_cycle_and_repricing.R.
folder <- "research_training_20261122"
forecasts <- read.csv(file.path(folder, "forecasts.csv"))
scores <- read.csv(file.path(folder, "scores.csv"))
shocks <- read.csv(file.path(folder, "interest_rate_sensitivities.csv"))
colors <- c(Actual = "#142D46", Benchmark = "#71839A", Hybrid = "#A55935",
            Hamilton = "#276C9D", Average = "#147B68")
ink <- "#152D44"
muted <- "#45586C"
grid <- "#DCE4EB"
average_name <- "Hamilton / 2% GDP gap forecast average"
hamilton_name <- "Revenue + Hamilton"
hybrid_name <- "Archived repeat-interest hybrid"
benchmark_name <- "Repeat last PPNR"

make_png <- function(name, draw) {
  png(file.path(folder, name), width = 2400, height = 1350, res = 180)
  on.exit(dev.off(), add = TRUE)
  draw()
}
line_grid <- function(x, y, limits, y_label, xs = x, labels = xs) {
  plot(x, y, type = "n", xlim = range(x), ylim = limits, axes = FALSE,
       xlab = "", ylab = "", las = 1)
  abline(h = axTicks(2), col = grid)
  axis(1, at = xs, labels = labels, tick = FALSE, col.axis = muted)
  axis(2, las = 1, tick = FALSE, col.axis = muted)
  mtext(y_label, side = 2, line = 2.45, cex = .85, col = muted)
}

comparison <- function() {
  par(mfrow = c(1, 2), mar = c(4.1, 4.4, 3.2, 1.1), oma = c(2, .4, 4.4, .4), family = "sans")
  ids <- c(benchmark_name, hybrid_name, average_name)
  pp <- subset(forecasts, Series == "PPNR" & Model %in% ids)
  for (scope in c("All 20 origins", "Seven later origins")) {
    z <- if (scope == "All 20 origins") pp else subset(pp, Origin >= "2020 Q3")
    h <- 1:9
    line_grid(h, h, c(0, 55), "PPNR MAPE (%)")
    abline(h = 25, col = "#9C7858", lty = 3)
    for (i in seq_along(ids)) {
      d <- z[z$Model == ids[i], ]
      m <- tapply(d$APE, d$Lead, mean)
      lines(h, m, type = "o", pch = 16, lwd = 2.7, cex = .65,
            col = colors[c("Benchmark", "Hybrid", "Average")[i]])
    }
    title(scope, adj = 0, col.main = ink, line = 1)
    mtext("Quarters ahead", 1, line = 2.33, col = muted)
    legend("topleft", c("Repeat last PPNR", "Prior repeat-interest hybrid", "GDP-gap forecast average"),
           col = colors[c("Benchmark", "Hybrid", "Average")], lwd = 2.5, pch = 16,
           bty = "n", text.col = ink, cex = .81)
  }
  mtext("Averaging two GDP-gap forecasts lowers PPNR errors in training",
        side = 3, outer = TRUE, adj = .02, line = 2, font = 2, col = ink, cex = 1.3)
  mtext("32-quarter estimation windows. Later paths overlap and remain part of training. Dotted line marks 25%.",
        side = 1, outer = TRUE, adj = .03, line = .3, col = muted, cex = .81)
}

paths <- function() {
  par(mfrow = c(2, 4), mar = c(2.9, 3.75, 2, .6), oma = c(2, .4, 4.45, .4), family = "sans")
  z <- subset(forecasts, Series == "NIR" & Origin >= "2020 Q3" &
                         Model %in% c(hybrid_name, hamilton_name, average_name))
  limits <- range(c(z$Actual, z$Forecast))
  for (origin in unique(z$Origin)) {
    d <- subset(z, Origin == origin)
    actual <- subset(d, Model == hybrid_name)
    line_grid(1:9, actual$Actual, limits, "", c(1, 3, 6, 9))
    lines(1:9, actual$Actual, lwd = 2.7, col = colors["Actual"])
    for (i in seq_len(3)) {
      model <- c(hybrid_name, hamilton_name, average_name)[i]
      lines(1:9, d$Forecast[d$Model == model], lwd = 2.3,
            col = colors[c("Hybrid", "Hamilton", "Average")[i]], lty = c(2, 1, 1)[i])
    }
    title(origin, adj = 0, col.main = ink, line = .5)
  }
  plot.new()
  legend("center", c("FR Y-9C actual", "Prior hybrid", "Hamilton gap", "GDP-gap average"),
         col = colors[c("Actual", "Hybrid", "Hamilton", "Average")], lwd = 2.5,
         lty = c(1, 2, 1, 1), bty = "n", text.col = ink, cex = .84)
  mtext("Non-interest revenue paths around the 2022–23 rate increases",
        side = 3, outer = TRUE, adj = .02, line = 2.2, font = 2, col = ink, cex = 1.27)
  mtext("Each panel is one forecast origin. X-axis is quarters ahead. Y-axis is USD billions. Training only.",
        side = 1, outer = TRUE, adj = .03, line = .4, col = muted, cex = .81)
}

drivers <- function() {
  par(mfrow = c(1, 2), mar = c(4.3, 5, 3.3, 1.5), oma = c(2.15, .4, 4.4, .5), family = "sans")
  cre_models <- c("Flat CRE", "Historical CRE drift", "CRE growth AR(1)",
                  "CRE tracks nominal GDP", "CRE activity and spread model")
  z <- subset(scores, Series == "CRE" & Group == "All 20")
  bars <- z$MAPE[match(cre_models, z$Model)]
  plot(NA, xlim = c(0, 7.7), ylim = c(.35, 5.8), axes = FALSE, xlab = "", ylab = "")
  axis(1, las = 1, tick = FALSE, col.axis = muted, cex.axis = .84)
  at <- 5:1
  rect(0, at - .27, bars, at + .27, col = c(colors["Benchmark"], rep(colors["Average"], 4)),
       border = NA)
  text(bars + .13, at, sprintf("%.2f%%", bars), adj = 0, col = ink, cex = .78)
  text(rep(.13, 5), at, c("Flat", "Historical growth", "AR(1) growth", "Nominal GDP", "Activity + spreads"),
       adj = 0, col = "white", cex = .81)
  title("CRE price forecasts", adj = 0, col.main = ink)
  mtext("Nine-quarter index MAPE (%)", 1, line = 2.45, col = muted, cex = .85)

  s <- subset(shocks, Model == "Common pass-through" & Requested_shock_pp == 1)
  means <- aggregate(cbind(II_change_USD_bn, IE_change_USD_bn, NII_change_USD_bn) ~ Lead, s, mean)
  line_grid(means$Lead, means$II_change_USD_bn, c(-.55, 2), "Change in USD billions")
  abline(h = 0, col = "#92A3B1", lty = 3)
  for (i in 1:3) lines(means$Lead, means[[i + 1L]], lwd = 2.6,
                        col = colors[c("Hamilton", "Hybrid", "Average")[i]])
  title("Interest response to a +100 bp rate path", adj = 0, col.main = ink)
  mtext("Quarters ahead", 1, line = 2.45, col = muted, cex = .85)
  legend("topleft", c("Gross income", "Gross expense", "Net interest income"),
         col = colors[c("Hamilton", "Hybrid", "Average")], lwd = 2.5, bty = "n", cex = .8)
  mtext("Forecasting CRE and tracing the response to rates",
        side = 3, outer = TRUE, adj = .02, line = 2, font = 2, col = ink, cex = 1.3)
  mtext("Training only. Rate response is the model's conditional sensitivity with term spread and balance-sheet exposures fixed.",
        side = 1, outer = TRUE, adj = .03, line = .3, col = muted, cex = .8)
}

make_png("training_ppnr_by_horizon.png", comparison)
make_png("later_training_revenue_paths.png", paths)
make_png("cre_and_rate_sensitivity.png", drivers)

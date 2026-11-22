# Run after evaluate_stability.R and estimate_error_bands.R.
out <- "research_training_20261122/followup"
f <- read.csv(file.path(out, "stability_forecasts.csv"))
bands <- read.csv(file.path(out, "training_empirical_bands.csv"))
colors <- c("#718398", "#3475AA", "#11836D")
ink <- "#182D43"
muted <- "#50647C"
grid <- "#DCE4EC"
draw <- function(filename, build) {
  png(file.path(out, filename), width = 2400, height = 1350, res = 180)
  on.exit(dev.off(), add = TRUE)
  build()
}
style <- function() par(mfrow = c(1, 2), mar = c(4.3, 4.9, 3.1, 1.4),
                         oma = c(2, .5, 3.8, .5), family = "sans", las = 1)
axes <- function(h, limits, label) {
  plot(h, h, type = "n", ylim = limits, axes = FALSE, xlab = "", ylab = "")
  abline(h = axTicks(2), col = grid)
  axis(1, at = h, tick = FALSE, col.axis = muted)
  axis(2, tick = FALSE, col.axis = muted)
  mtext("Quarters ahead", side = 1, line = 2.35, col = muted)
  mtext(label, side = 2, line = 2.62, col = muted, las = 0)
}
title_line <- function(main, foot) {
  mtext(main, side = 3, outer = TRUE, adj = .023, line = 1.6, font = 2, cex = 1.27, col = ink)
  mtext(foot, side = 1, outer = TRUE, adj = .025, line = .15, cex = .82, col = muted)
}

draw("followup_model_scores.png", function() {
  style()
  ids <- c("Repeat last PPNR", "GDP-gap revenue average", "Equal cost and operating-margin forecasts")
  for (late in c(FALSE, TRUE)) {
    z <- if (late) subset(f, Origin >= "2020 Q3") else f
    h <- 1:9
    axes(h, c(0, 54), "PPNR MAPE (%)")
    abline(h = 25, lty = 3, col = "#9B6646")
    for (j in seq_along(ids)) {
      m <- z[z$Model == ids[j], ]
      lines(h, tapply(m$APE, m$Lead, mean), col = colors[j], lwd = 2.7, type = "o", pch = 16, cex = .65)
    }
    legend("topleft", c("Repeat last PPNR", "GDP-gap revenue average", "Equal operating forecast"),
           col = colors, lwd = 2.5, pch = 16, bty = "n", text.col = ink, cex = .82)
    title(if (late) "Seven later origins" else "All 20 origins", adj = 0, line = 1, col.main = ink)
  }
  title_line("Compensation and operating margin improve training PPNR",
             "32-quarter firm windows. Rates and firm inputs were cut at each origin. The dotted line is 25%.")
})

draw("training_error_bands.png", function() {
  style()
  use <- subset(bands, Model == "Equal cost and operating-margin forecasts" &
                 Nominal == .8 & Type == "Quarterly" & Origin %in% c("2020 Q3", "2022 Q1"))
  limits <- range(use$Lower, use$Upper, use$Actual)
  for (o in c("2020 Q3", "2022 Q1")) {
    d <- use[use$Origin == o, ]
    x <- d$Horizon
    axes(x, limits, "Quarterly PPNR (USD bn)")
    polygon(c(x, rev(x)), c(d$Lower, rev(d$Upper)), col = adjustcolor(colors[3L], .20), border = NA)
    lines(x, d$Forecast, col = colors[3L], lwd = 2.9)
    lines(x, d$Actual, col = ink, lwd = 2.7, type = "o", pch = 16, cex = .62)
    legend("topright", c("FR Y-9C actual", "Forecast", "80% empirical band"),
           col = c(ink, colors[3L], adjustcolor(colors[3L], .20)),
           lwd = c(2.6, 2.6, 7), bty = "n", cex = .80)
    title(paste("Forecast start", o), adj = 0, line = 1, col.main = ink)
  }
  title_line("The error bands reflect a short calibration history",
             "Each band is based on nine-quarter paths complete by its forecast start. These are training illustrations.")
})

draw("fed_2025_challenger_sensitivity.png", function() {
  style()
  d <- read.csv(file.path(out, "fed_2025_challenger_paths.csv"))
  d <- subset(d, Interest_method == "Damped margin change")
  base <- subset(d, Scenario == "Baseline")
  severe <- subset(d, Scenario == "Severely adverse")
  h <- 1:9
  for (measure in c("PPNR", "Cumulative_PPNR")) {
    cumulative <- measure == "Cumulative_PPNR"
    limits <- if (cumulative) c(0, 35) else c(0, 5)
    axes(h, limits, if (cumulative) "Cumulative PPNR (USD bn)" else "Quarterly PPNR (USD bn)")
    lines(h, base[[measure]], col = colors[2L], lwd = 2.7, type = "o", pch = 16, cex = .66)
    lines(h, severe[[measure]], col = "#AE5834", lwd = 2.7, type = "o", pch = 16, cex = .66)
    if (cumulative) points(9, 27, col = ink, pch = 18, cex = 1.35)
    title(if (cumulative) "Nine-quarter cumulative projection" else "Quarterly projection",
          adj = 0, line = 1, col.main = ink)
    legend("topleft",
           if (cumulative) c("Fed baseline inputs", "Fed severely adverse inputs", "Fed’s published severe total")
           else c("Fed baseline inputs", "Fed severely adverse inputs"),
           col = c(colors[2L], "#AE5834", ink)[seq_len(if (cumulative) 3L else 2L)],
           lty = c(1, 1, 0)[seq_len(if (cumulative) 3L else 2L)],
           pch = c(16,16,18)[seq_len(if (cumulative) 3L else 2L)], bty = "n", cex = .81)
  }
  title_line("The 2025 Fed severe path lowers the challenger’s PPNR",
             "USD billions. Published domestic macro paths used from 2025 Q1. Firm balances frozen at 2024 Q2.")
})

draw("macro_vintage_training_comparison.png", function() {
  style()
  vintage <- read.csv(file.path(out, "alfred_control_forecasts.csv"))
  vintages <- c("Revised credit and labor", "As-of credit and labor")
  h <- 1:9
  for (late in c(FALSE, TRUE)) {
    macro <- if (late) subset(vintage, Origin >= "2020 Q3") else vintage
    repeat_last <- subset(f, Model == "Repeat last PPNR" & (!late | Origin >= "2020 Q3"))
    axes(h, c(0, 55), "Mean absolute percentage error (%)")
    abline(h = 25, lty = 3, col = "#9B6646")
    lines(h, tapply(repeat_last$APE, repeat_last$Lead, mean), col = colors[1L], lwd = 2.6, lty = 2)
    for (j in seq_along(vintages)) {
      m <- macro[macro$Model == vintages[j], ]
      error <- 100 * abs(m$PPNR / m$PPNR_actual - 1)
      lines(h, tapply(error, m$Lead, mean), col = colors[j + 1L], lwd = 2.7,
            type = "o", pch = 16, cex = .64)
    }
    legend("topleft", c("Repeat last PPNR", "Revised credit and labor", "Archived credit and labor"),
           col = colors, lwd = 2.5, lty = c(2, 1, 1), pch = c(NA_integer_, 16L, 16L),
           bty = "n", text.col = ink, cex = .84)
    title(if (late) "Seven later origins" else "All 20 origins", adj = 0, line = 1, col.main = ink)
  }
  title_line("Archived macro inputs lower training PPNR error",
             "Both modeled paths use archived GDP and 32-quarter estimation windows. The dotted line is 25%.")
})

draw("fed_2026_transmission_sensitivity.png", function() {
  style()
  paths <- read.csv(file.path(out, "fed_2026_followup_paths.csv"))
  paths <- subset(paths, Bridge == "2025 baseline bridge" & Interest_method == "Damped margin change")
  curves <- list(
    subset(paths, Scenario == "Baseline" & Control_link == "Original independent paths"),
    subset(paths, Scenario == "Severely adverse" & Control_link == "Original independent paths"),
    subset(paths, Scenario == "Severely adverse" & Control_link == "Credit and unemployment"))
  palette <- c(colors[2L], "#B96236", "#8A456B")
  h <- 1:9
  for (measure in c("PPNR", "Cumulative_PPNR")) {
    cumulative <- measure == "Cumulative_PPNR"
    limits <- if (cumulative) c(-8, 46) else c(-4, 6)
    axes(h, limits, if (cumulative) "Cumulative PPNR (USD bn)" else "Quarterly PPNR (USD bn)")
    abline(h = 0, col = "#9AA9B6")
    for (j in seq_along(curves)) {
      lines(h, curves[[j]][[measure]], col = palette[j], lwd = 2.7, type = "o", pch = 16, cex = .64)
    }
    if (cumulative) points(9, 41.9, col = ink, pch = 18, cex = 1.35)
    legend("topleft", c("Baseline", "Severe, original controls", "Severe, linked credit and labor",
                        if (cumulative) "Fed’s published severe total"),
           col = c(palette, if (cumulative) ink), lwd = c(2, 2, 2, if (cumulative) NA_real_),
           pch = c(16, 16, 16, if (cumulative) 18), bty = "n", text.col = ink, cex = .82)
    title(if (cumulative) "Nine-quarter totals" else "Quarterly paths", adj = 0, line = 1, col.main = ink)
  }
  title_line("2026 stress PPNR depends heavily on how credit enters the model",
             "Domestic scenarios from 2026 Q1. The model uses 2024 Q2 company balances and a six-quarter bridge.")
})

draw("fed_2026_channel_contributions.png", function() {
  channels <- read.csv(file.path(out, "fed_2026_channel_contributions.csv"))
  channels <- channels[order(channels$PPNR, decreasing = TRUE), ]
  par(mar = c(4.2, 10.1, 2, 4.6), oma = c(2.4, .5, 4.25, .5), family = "sans", las = 1,
      col.axis = ink)
  values <- channels$PPNR
  x <- barplot(values, names.arg = channels$Channel, horiz = TRUE, xlim = c(-18, 5),
               axes = FALSE, border = NA, col = ifelse(values < 0, "#AB5C3C", colors[3L]),
               cex.names = 1.02, space = .37, xlab = "")
  abline(v = 0, col = muted, lwd = 1)
  axis(1, at = seq(-15, 5, 5), tick = FALSE, col.axis = muted)
  loss <- values < 0
  text(values[loss] - .25, x[loss], sprintf("%+.2f", values[loss]), adj = 1, col = ink, cex = .94)
  text(values[!loss] + .25, x[!loss], sprintf("%+.2f", values[!loss]), adj = 0, col = ink, cex = .94)
  mtext("Contribution to nine-quarter PPNR (USD bn)", side = 1, line = 2.3, col = muted)
  title_line("Equity and credit drive the model’s 2026 stress loss",
             "The seven effects add to the $31.74bn drop from the model’s baseline. Effects are averaged across shock orderings.")
})

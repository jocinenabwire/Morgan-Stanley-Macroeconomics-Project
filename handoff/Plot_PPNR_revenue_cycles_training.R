# Render the cycle timeline and forecast comparison after the training run.
out <- file.path("results", "ppnr_revenue_cycles_training")
scores <- read.csv(file.path(out, "scores.csv"))
forecast <- read.csv(file.path(out, "forecasts.csv"))
fed <- read.csv("data_splits/training_macro/cycle_indicators/FEDFUNDS.csv")
decimal <- function(d) {
  date <- as.Date(d)
  as.integer(format(date, "%Y")) + (as.integer(format(date, "%m")) - 1) / 12
}
quarter_number <- function(q) as.integer(substr(q, 1, 4)) + (as.integer(substr(q, 7, 7)) - 1) / 4
reference <- subset(forecast, Model == "Repeat last PPNR")
origins <- unique(reference$Origin)
first <- tapply(quarter_number(reference$Target), factor(reference$Origin, levels = origins), min)
last <- tapply(quarter_number(reference$Target), factor(reference$Origin, levels = origins), max)
old_hike_origins <- sum(first <= 2018.75 & last >= 2015.75)
late <- origins >= "2020 Q3"

ink <- "#192D43"
muted <- "#53697E"
blue <- "#216D9B"
green <- "#29785F"
soft <- "#DCE6EE"
early_band <- "#DDECF8"
late_band <- "#DDEFDF"
phase_bands <- function() {
  limits <- par("usr")
  rect(2015 + 11/12, limits[3], 2019, limits[4], col = early_band, border = NA)
  rect(2022 + 2/12, limits[3], 2023 + 7/12, limits[4], col = late_band, border = NA)
}
page_header <- function(title, subtitle) {
  mtext(title, side = 3, outer = TRUE, adj = .012, line = 2.5, font = 2, cex = 1.38, col = ink)
  mtext(subtitle, side = 3, outer = TRUE, adj = .012, line = .89, cex = .86, col = muted)
}
note <- function(x) mtext(x, side = 1, outer = TRUE, adj = .012, line = .6, cex = .73, col = muted)
plot_timeline <- function() {
  layout(matrix(1:2), heights = c(1, 1.34))
  par(oma = c(3.1, .65, 4.8, .7), mar = c(1.5, 6.1, .65, 1.2), las = 1, xaxs = "i")
  xlim <- c(2015, 2024.5)
  plot(decimal(fed$observation_date), fed$FEDFUNDS, type = "n", xlim = xlim, ylim = c(0, 6.5),
       axes = FALSE, xlab = "", ylab = "")
  phase_bands()
  abline(h = 0:6, col = soft)
  lines(decimal(fed$observation_date), fed$FEDFUNDS, col = ink, lwd = 3)
  axis(2, at = 0:6, col.axis = muted, lwd = 0, cex.axis = .87)
  mtext("Effective federal funds rate (%)", side = 2, line = 2.0, las = 0, col = muted, cex = .87)
  text(2017.45, 5.85, "Dec 2015 to Dec 2018 hikes", font = 2, col = blue, cex = .91)
  text(2022.89, 6.14, "Mar 2022 to Jul 2023 hikes", font = 2, col = green, cex = .87)
  points(2019 + 6/12, fed$FEDFUNDS[match("2019-07-01", fed$observation_date)], pch = 16, col = ink, cex = .76)
  text(2019.53, 2.44, "First cut · Jul 2019", pos = 4, col = muted, cex = .76)
  par(mar = c(3.65, 6.1, 1.9, 1.2))
  y <- rev(seq_along(origins))
  start <- quarter_number(origins)
  plot(start, y, type = "n", xlim = xlim, ylim = c(.4, 20.7),
       axes = FALSE, xlab = "", ylab = "")
  phase_bands()
  abline(v = 2015:2024, col = soft)
  segments(first, y, last, y, lwd = 2.8, col = ifelse(late, green, blue))
  points(start, y, pch = 16, col = ifelse(late, green, blue), cex = .72)
  ticks <- c(1, 4, 7, 10, 13, 14, 17, 20)
  axis(2, at = y[ticks], labels = origins[ticks], col.axis = muted, lwd = 0, cex.axis = .75)
  axis(1, at = 2015:2024, col.axis = muted, lwd = 0, cex.axis = .86)
  mtext("Nine-quarter training forecasts", side = 3, adj = 0, line = .62, cex = 1.0, font = 2, col = ink)
  mtext("Calendar year", side = 1, line = 2.1, cex = .85, col = muted)
  text(2015.21, 2.7, sprintf("%d paths include an earlier hiking quarter.\nThe latest seven origins are shown in green.", old_hike_origins),
       adj = 0, col = muted, cex = .78)
  page_header("Two Fed hiking cycles in the training data",
              "Monthly effective federal funds rate and the 20 rolling forecast windows")
  note("Dots show forecast origins. Bars show their target quarters. The training sample ends in 2024 Q2. Sources: Federal Reserve and FRED (FEDFUNDS).")
}
plot_results <- function() {
  selection <- subset(scores, Scope == "All 20 origins")
  family_names <- c("Business", "Credit", "Employment", "Treasury", "Balance sheet")
  best <- vapply(family_names, function(family) {
    sub <- selection[selection$Family == family, ]
    sub$Model[which.min(sub$NIR_APE)]
  }, character(1))
  picks <- c("Eight-quarter revenue blend", "Compact OLS", unname(best))
  short <- c("8Q revenue blend", "Compact OLS",
      sub(" \\| .*", "", unname(best)))
  y <- rev(seq_along(picks))
  layout(matrix(1:2, nrow = 1), widths = c(1.2, 1))
  par(oma = c(3.15, .65, 4.8, .7), mar = c(3.7, 10.2, 2.4, .95), las = 1, xaxs = "i")
  one <- function(scope, metric, xlim, title, show_labels) {
    sub <- scores[scores$Scope == scope, ]
    values <- sub[[metric]][match(picks, sub$Model)]
    plot(values, y, type = "n", xlim = xlim, ylim = c(.4, 7.68),
         axes = FALSE, xlab = "", ylab = "")
    abline(v = axTicks(1), col = soft)
    for (i in seq_along(y)) {
      segments(0, y[i], values[i], y[i], lwd = 2, col = if (i <= 2) green else blue)
    }
    points(values, y, pch = 16, col = c(rep(green, 2), rep(blue, 5)), cex = .98)
    text(values, y, sprintf("%.1f%%", values), pos = 4, cex = .84, col = ink)
    if (show_labels) axis(2, at = y, labels = short, lwd = 0, tick = FALSE, cex.axis = .77, col.axis = ink)
    axis(1, lwd = 0, col.axis = muted, cex.axis = .84)
    mtext("MAPE (%)", side = 1, line = 2.25, cex = .85, col = muted)
    title(title, adj = 0, line = .8, col.main = ink)
  }
  one("All 20 origins", "NIR_APE", c(0, 20), "Non-interest income  |  All 20 origins", TRUE)
  par(mar = c(3.7, .85, 2.4, 1.15))
  one("Later 7, quarters 7–9", "PPNR_APE", c(0, 75), "PPNR  |  Later origins, quarters 7–9", FALSE)
  page_header("The cycle indicators fell short of the revenue blend",
              "Same interest and expense paths across these forecasts  ·  Lower MAPE is better")
  note("Each blue row uses the specification with the lowest full-training revenue MAPE within its indicator group. The same specification appears in both panels.")
}
save_plot <- function(filename, plot) {
  png(file.path(out, filename), width = 2000, height = 1080, res = 156, bg = "white")
  on.exit(dev.off())
  plot()
}
save_plot("fed_cycles_and_training_origins.png", plot_timeline)
save_plot("cycle_revenue_forecast_comparison.png", plot_results)
if (interactive()) {
  plot_timeline()
  plot_results()
}

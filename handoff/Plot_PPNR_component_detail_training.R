# Source in RStudio from the project root after the training forecast runs.
# This script uses the same seven later training origins as the source charts.
scope <- function(x) subset(x, Origin >= "2020 Q3" & Origin <= "2022 Q1")
forecast <- scope(read.csv("results/ppnr_rate_regime_training/forecasts.csv"))
direct <- subset(forecast, Model == "Direct NII macro + compact")
last <- subset(forecast, Model == "Repeat last PPNR")
order_paths <- function(x) x[order(x$Origin, x$Lead), ]
direct <- order_paths(direct)
last <- order_paths(last)
key <- function(x) paste(x$Origin, x$Lead, x$Target)
stopifnot(identical(key(direct), key(last)), nrow(direct) == 63L,
          all(table(direct$Lead) == 7L), all(direct$Target <= "2024 Q2"))
add_net <- function(x) {
  for (prefix in c("Actual_", "Forecast_")) {
    value <- function(k) x[[paste0(prefix, k)]]
    stopifnot(max(abs(value("NII") - value("II") + value("IE"))) < 1e-9)
    x[[paste0(prefix, "Net_NIR")]] <- value("NIR") - value("NIE")
    stopifnot(max(abs(value("PPNR") - value("NII") - value("Net_NIR"))) < 1e-9)
  }
  x
}
direct <- add_net(direct)
last <- add_net(last)
labels <- c(II = "Interest income", IE = "Interest expense", NIR = "Non-interest income",
            NIE = "Non-interest expense", NII = "Net interest income",
            Net_NIR = "Net non-interest income", PPNR = "PPNR")
summarize <- function(leads) {
  take <- direct$Lead %in% leads
  do.call(rbind, lapply(names(labels), function(t) {
    a <- direct[[paste0("Actual_", t)]][take]
    stopifnot(all(a != 0), identical(a, last[[paste0("Actual_", t)]][take]))
    f <- direct[[paste0("Forecast_", t)]][take] - a
    b <- last[[paste0("Forecast_", t)]][take] - a
    m <- mean(100 * abs(f / a))
    r <- mean(100 * abs(b / a))
    data.frame(Component = t, Label = labels[[t]], Observations = sum(take),
      Model_MAPE = m, Repeat_MAPE = r, Model_as_pct_of_repeat = 100 * m / r,
      Model_MAE_USD_bn = mean(abs(f)), Repeat_MAE_USD_bn = mean(abs(b)),
      Model_Bias_USD_bn = mean(f), Repeat_Bias_USD_bn = mean(b),
      Min_absolute_actual_USD_bn = min(abs(a)))
  }))
}
full <- summarize(1:9)
by_horizon <- do.call(rbind, lapply(1:9, function(h) data.frame(Lead = h, summarize(h))))
out <- file.path("results", "ppnr_component_charts")
dir.create(out, recursive = TRUE, showWarnings = FALSE)
write.csv(full, file.path(out, "full_nine_quarter_component_mape.csv"), row.names = FALSE)
write.csv(by_horizon, file.path(out, "component_mape_by_horizon.csv"), row.names = FALSE)
assembled <- read.csv("results/ppnr_component_repeat_training/assembled_ppnr_by_horizon.csv")

ink <- "#20334A"
muted <- "#526579"
gray <- "#748499"
blue <- "#186B99"
orange <- "#AA562E"
green <- "#267A67"
purple <- "#786299"
grid <- "#E4EAF0"
quiet <- function(side, ...) axis(side, col.axis = muted, col.ticks = grid, las = 1, ...)
keyline <- function(values, color, type = 1L, point = 16L) {
  lines(1:9, values, type = "o", pch = point, cex = .52, lwd = 2.25, col = color, lty = type)
}
header <- function(title, footer) {
  mtext(title, side = 3, outer = TRUE, adj = .013, line = .7, cex = 1.25, font = 2, col = ink)
  mtext(footer, side = 1, outer = TRUE, adj = .013, line = .5, cex = .78, col = muted)
}
plot_vs_last <- function() {
  layout(matrix(1:2, nrow = 1), widths = c(1.19, 1))
  old <- par(oma = c(2.8, .45, 3.1, .45))
  on.exit({layout(matrix(1)); par(old)})
  par(mar = c(4.7, 10.2, 3.8, .7))
  pos <- rev(seq_len(nrow(full)))
  ratio <- full$Model_as_pct_of_repeat
  plot(NA, xlim = c(0, 339), ylim = c(.43, 8.48), xaxs = "i", yaxs = "i",
       axes = FALSE, xlab = "", ylab = "", bty = "n")
  segments(0, pos - .43, 337, pos - .43, col = grid)
  rect(0, pos - .22, ratio, pos + .22, col = ifelse(ratio <= 100, blue, orange), border = NA)
  segments(100, .52, 100, 7.41, col = gray, lwd = 1.15, lty = 2L)
  axis(2, at = pos, labels = full$Label, tick = FALSE, las = 1, col.axis = ink, cex.axis = .87, line = -.3)
  text(ratio + 5, pos, sprintf("%.0f%%", ratio), pos = 4L, col = ink, cex = .77)
  text(263, pos, sprintf("%.2f%%", full$Model_MAPE), col = ink, cex = .81)
  text(315, pos, sprintf("%.2f%%", full$Repeat_MAPE), col = ink, cex = .81)
  text(c(263, 315), 7.86, c("Model", "Repeat last"), col = muted, font = 2, cex = .83)
  quiet(1, at = c(0, 50, 100, 150, 200), labels = paste0(c(0, 50, 100, 150, 200), "%"),
        tick = FALSE, cex.axis = .76)
  title("Full nine-quarter MAPE", adj = 0, line = .5, col.main = ink)
  mtext("Model MAPE as a share of repeat-last MAPE", side = 1, line = 2.25, col = muted, cex = .8)
  par(mar = c(4.7, 4.4, 3.8, 1.4))
  strategies <- c("Repeat last PPNR", "Repeat both interest lines + compact non-interest",
                  "Direct NII macro + compact origin-selected mix")
  rates <- lapply(strategies, function(k) {
    v <- subset(assembled, Strategy == k)
    stopifnot(nrow(v) == 9L, all(v$Origins == 7L))
    v$MAPE[order(v$Lead)]
  })
  plot(1:9, rates[[1L]], type = "n", ylim = c(0, 63), bty = "n", xaxt = "n",
       col.axis = muted, las = 1, xlab = "", ylab = "", cex.axis = .84)
  abline(h = axTicks(2), col = grid)
  abline(h = 25, col = gray, lty = 3L)
  quiet(1, at = 1:9, tick = FALSE, cex.axis = .84)
  keyline(rates[[1L]], gray, 2L)
  keyline(rates[[2L]], blue)
  keyline(rates[[3L]], green)
  legend("topleft", legend = c("Repeat last PPNR", "Repeat interest, model non-interest", "Origin-selected mix"),
         col = c(gray, blue, green), lty = c(2, 1, 1), lwd = 2.25, bty = "n", cex = .77, text.col = ink)
  title("PPNR MAPE by forecast horizon", adj = 0, line = .5, col.main = ink)
  mtext("PPNR MAPE (%)", side = 2, line = 2.5, col = muted, cex = .81)
  mtext("Quarters ahead", side = 1, line = 2.25, col = muted, cex = .81)
  header("Morgan Stanley  |  Each component versus repeating last",
    "Seven later training origins, 2020 Q3–2022 Q1. Left uses 63 errors per row (7 origins × 9 horizons). Right uses 7 per point.")
}

plot_combine <- function() {
  layout(matrix(c(1, 1, 2, 2, 3:6, 7:10), nrow = 3, byrow = TRUE),
         heights = c(1.28, 1, 1))
  old <- par(oma = c(2.8, .45, 3.1, .45))
  on.exit({layout(matrix(1)); par(old)})
  bias <- function(k) by_horizon$Model_Bias_USD_bn[by_horizon$Component == k]
  signed <- function(series, names, colors, types, text) {
    par(mar = c(3.35, 4.2, 3.15, 1.4))
    bounds <- range(0, unlist(series))
    bounds[2L] <- bounds[2L] + .29 * diff(bounds)
    plot(1:9, series[[1L]], ylim = bounds, type = "n", xaxt = "n", bty = "n", las = 1,
         col.axis = muted, xlab = "", ylab = "", cex.axis = .85)
    abline(h = axTicks(2), col = grid)
    abline(h = 0, col = gray, lty = 3L)
    quiet(1, at = 1:9, tick = FALSE, cex.axis = .82)
    for (i in seq_along(series)) keyline(series[[i]], colors[i], types[i])
    legend("topleft", legend = names, col = colors, lty = types, lwd = 2.25, ncol = 2,
           bty = "n", cex = .75, text.col = ink)
    title(text, adj = 0, line = .65, col.main = ink, cex.main = 1)
    mtext("Signed contribution (USD bn)", side = 2, line = 2.5, cex = .76, col = muted)
    mtext("Quarters ahead", side = 1, line = 1.7, cex = .77, col = muted)
  }
  signed(list(bias("II"), -bias("IE"), bias("NIR"), -bias("NIE")),
         c("Interest income", "Less interest expense", "Non-interest income", "Less non-interest expense"),
         c(blue, orange, green, purple), rep(1L, 4L), "Gross component errors")
  signed(list(bias("NII"), bias("Net_NIR"), bias("PPNR")),
         c("Net interest income", "Net non-interest income", "PPNR"),
         c(blue, green, ink), c(1L, 1L, 2L), "Net component errors and total PPNR")
  for (t in names(labels)) {
    par(mar = c(3.25, 3.55, 3.9, 1.05))
    d <- subset(by_horizon, Component == t)
    g <- subset(full, Component == t)
    top <- max(d$Model_MAPE, d$Repeat_MAPE)
    plot(d$Lead, d$Model_MAPE, ylim = c(0, 1.08 * top), type = "n", xaxt = "n", bty = "n",
         las = 1, col.axis = muted, xlab = "", ylab = "", cex.axis = .72)
    abline(h = axTicks(2), col = grid)
    quiet(1, at = c(1, 3, 5, 7, 9), tick = FALSE, cex.axis = .72)
    keyline(d$Repeat_MAPE, gray, 2L)
    keyline(d$Model_MAPE, blue)
    title(labels[[t]], adj = 0, line = 2, cex.main = .97, col.main = ink)
    mtext(sprintf("Full 9Q:  %.2f%% model   |   %.2f%% repeat last", g$Model_MAPE, g$Repeat_MAPE),
          adj = 0, side = 3, line = .7, cex = .68, col = muted)
    mtext("MAPE (%)", side = 2, line = 2.15, cex = .69, col = muted)
    mtext("Quarters ahead", side = 1, line = 1.6, cex = .68, col = muted)
  }
  par(mar = c(3.25, 2, 3.9, .65))
  plot.new()
  legend("topleft", legend = c("Direct NII model + compact OLS", "Repeat last component"),
         col = c(blue, gray), lwd = 2.25, lty = c(1L, 2L), bty = "n", cex = .82, text.col = ink)
  text(.025, .53, paste("Top charts show mean signed errors.",
    "Expense errors enter PPNR with a minus sign.", "Lower charts show MAPE by horizon.",
    "Vertical scales vary by component.", sep = "\n"), adj = c(0, 1), cex = .75, col = muted)
  header("Morgan Stanley  |  How component errors combine",
    "Seven later training origins. Net interest = interest income minus interest expense. Net non-interest = non-interest income minus non-interest expense.")
}
save_plot <- function(name, width, height, draw) {
  png(file.path(out, name), width = width, height = height, res = 150, bg = "white")
  on.exit(dev.off())
  draw()
}
save_plot("component_mape_vs_repeat_last.png", 2050L, 760L, plot_vs_last)
save_plot("how_component_errors_combine.png", 2130L, 1500L, plot_combine)
if (interactive()) {
  plot_vs_last()
  plot_combine()
}
print(full, row.names = FALSE)

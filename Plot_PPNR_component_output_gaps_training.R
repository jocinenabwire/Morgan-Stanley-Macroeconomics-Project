# Render the GDP gap and Y-9C expense share diagnostics.
folder <- file.path("results", "ppnr_component_output_gaps_training")
gap <- read.csv(file.path(folder, "indicators.csv"), check.names = FALSE)
expense <- read.csv(file.path(folder, "compensation_share.csv"))
stopifnot(identical(gap$Quarter, expense$Quarter))
x <- seq_len(nrow(gap))
ticks <- which(endsWith(gap$Quarter, "Q1") & as.integer(substr(gap$Quarter, 1, 4)) %% 3L == 0)
tick_date <- substr(gap$Quarter[ticks], 1L, 4L)
ink <- "#1B2D44"
muted <- "#526779"
grid <- "#DFE8EF"
blue <- "#206F9D"
green <- "#2E7D63"
gray <- "#858E9D"
plot_diagnostics <- function() {
  layout(matrix(1:2, nrow = 1), widths = c(1.19, 1))
  par(oma = c(3.2, .5, 4.65, .5), mar = c(3.9, 4.2, 2.35, 1.1), las = 1, yaxs = "i")
  names_gap <- c("GDP gap vs 2% trend", "GDP gap, one-sided HP", "CBO output gap (revised)")
  g <- gap[names_gap]
  cols <- c(blue, green, gray)
  plot(x, g[[1]], type = "n", ylim = c(-10, 6.6), axes = FALSE, xlab = "", ylab = "")
  abline(h = seq(-10, 5, 2.5), col = grid)
  abline(h = 0, col = "#8D9CAB", lty = 2L)
  for (i in seq_along(g)) lines(x, g[[i]], lwd = 2.7, col = cols[i], lty = c(1, 1, 2)[i])
  legend("topleft", c("2% growth trend", "One-sided HP trend", "Revised CBO potential"),
         col = cols, lwd = 2.5, lty = c(1, 1, 2), ncol = 2L, cex = .79, bty = "n", text.col = ink)
  axis(1, at = ticks, labels = tick_date, lwd = 0, cex.axis = .87, col.axis = muted)
  axis(2, at = seq(-10, 5, 2.5), lwd = 0, cex.axis = .85, col.axis = muted)
  title("Real GDP above or below trend", adj = 0, line = .7, col.main = ink)
  mtext("Gap (% of estimated trend)", side = 2, line = 2.73, las = 0, cex = .86, col = muted)
  mtext("Calendar year", side = 1, line = 2.05, cex = .85, col = muted)

  avg <- mean(expense$Share_pct)
  plot(x, expense$Share_pct, type = "n", ylim = c(45, 73), axes = FALSE, xlab = "", ylab = "")
  abline(h = seq(45, 70, 5), col = grid)
  lines(x, expense$Share_pct, lwd = 2.65, col = blue)
  abline(h = avg, col = gray, lwd = 2, lty = 2L)
  legend("topleft", c("Quarterly FR Y-9C share", sprintf("Average %.1f%%", avg)),
         col = c(blue, gray), lwd = 2.5, lty = c(1, 2), ncol = 2L, cex = .78, bty = "n", text.col = ink)
  axis(1, at = ticks, labels = tick_date, lwd = 0, cex.axis = .87, col.axis = muted)
  axis(2, at = seq(45, 70, 5), lwd = 0, cex.axis = .85, col.axis = muted)
  title("Compensation share of non-interest expense", adj = 0, line = .7, col.main = ink)
  mtext("Share of expense (%)", side = 2, line = 2.73, las = 0, cex = .86, col = muted)
  mtext("Calendar year", side = 1, line = 2.05, cex = .85, col = muted)
  mtext("GDP gaps and Morgan Stanley compensation", side = 3, outer = TRUE, adj = .012,
        line = 2.42, cex = 1.44, font = 2, col = ink)
  mtext("Training sample  ·  2009 Q1 to 2024 Q2", side = 3, outer = TRUE, adj = .012,
        line = .89, cex = .85, col = muted)
  mtext("The GDP gap crosses zero under each trend estimate. Compensation is a large and varying share of quarterly expense.",
        side = 1, outer = TRUE, adj = .012, line = 1.48, cex = .78, col = ink)
  mtext("Sources: BEA real GDP, CBO potential GDP, Morgan Stanley FR Y-9C compensation and non-interest expense.",
        side = 1, outer = TRUE, adj = .012, line = .44, cex = .77, col = muted)
}
png(file.path(folder, "gdp_gaps_and_compensation_share.png"), width = 2160, height = 940, res = 160, bg = "white")
tryCatch(plot_diagnostics(), finally = dev.off())
if (interactive()) plot_diagnostics()

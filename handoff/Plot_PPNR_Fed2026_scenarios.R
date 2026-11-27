# Run the Fed 2026 scenario script first, then source this file in RStudio.
folder <- file.path("results", "ppnr_fed_2026")
z <- subset(read.csv(file.path(folder, "quarterly_ppnr.csv")), Bridge == "2025 baseline bridge")
fed <- read.csv(file.path(folder, "fed_table_a20.csv"))
cases <- expand.grid(Scenario = c("Baseline", "Severely adverse"),
                     Model = c("Split trading, fees and costs", "Compact non-interest"),
                     stringsAsFactors = FALSE)
paths <- lapply(seq_len(nrow(cases)), function(i) {
  z[z$Scenario == cases$Scenario[i] & z$Model == cases$Model[i], ]
})
quarter <- paths[[1L]]$Quarter
stopifnot(length(quarter) == 9L,
          all(vapply(paths, function(x) identical(x$Quarter, quarter), logical(1))))
ink <- "#213246"
muted <- "#556477"
palette <- rep(c("#136695", "#BA5628"), 2L)
line_types <- rep(c(1L, 2L), each = 2L)
x <- seq_along(quarter)
labels <- c("Baseline, split", "Severely adverse, split", "Baseline, compact", "Severely adverse, compact")

plot_panel <- function(column, title, federal_point = FALSE) {
  ys <- lapply(paths, `[[`, column)
  upper <- max(c(unlist(ys), if (federal_point) fed$PPNR else NA_real_), na.rm = TRUE)
  plot(x, ys[[1L]], type = "n", ylim = c(0, upper * 1.12), xlab = "", ylab = "", xaxt = "n",
       las = 1, bty = "n", col.axis = muted, cex.axis = .85)
  abline(h = axTicks(2), col = "#E2E8EF")
  axis(1, at = c(1, 3, 5, 7, 9), labels = quarter[c(1, 3, 5, 7, 9)], tick = FALSE,
       col.axis = muted, cex.axis = .72)
  mtext("USD billions", side = 2, line = 2.5, cex = .83, col = muted)
  title(main = title, adj = 0, line = .8, col.main = ink)
  for (i in seq_along(ys)) {
    lines(x, ys[[i]], lwd = 2.6, lty = line_types[i], col = palette[i])
    points(x, ys[[i]], pch = 16L, cex = .52, col = palette[i])
  }
  if (federal_point) {
    points(9, fed$PPNR, pch = 23L, bg = "white", col = ink, cex = 1.28, lwd = 1.5)
    text(8.74, fed$PPNR, sprintf("Fed adverse total  $%.1fbn", fed$PPNR),
         col = ink, pos = 2L, cex = .81)
  }
}
draw <- function() {
  old <- par(mfrow = c(1L, 2L), mar = c(3.8, 4.1, 3, 1.4), oma = c(4.1, .6, 3.1, .5))
  on.exit(par(old))
  plot_panel("PPNR", "Quarterly PPNR")
  plot_panel("Cumulative_PPNR", "Cumulative PPNR", TRUE)
  par(mfg = c(1, 1))
  legend("bottomleft", inset = c(0, -.41), xpd = NA, legend = labels, ncol = 2L,
         col = palette, lwd = 2.5, lty = line_types, bty = "n", cex = .77, text.col = ink)
  mtext("Morgan Stanley  |  Fed 2026 domestic scenarios", side = 3, outer = TRUE,
        line = .65, adj = .016, font = 2, cex = 1.28, col = ink)
  mtext("Company data through 2024 Q2. The Fed marker is the published nine-quarter supervisory total.",
        side = 1, outer = TRUE, adj = .016, line = .3, cex = .8, col = muted)
}
save_figure <- function() {
  png(file.path(folder, "fed_2026_ppnr_comparison.png"), width = 1490L, height = 685L,
      res = 135, bg = "white")
  on.exit(dev.off())
  draw()
}
save_figure()
if (interactive()) draw()

# Source from the project root in RStudio after running the candidate models.
# Both figures are also saved as PNGs in the results folder.
outdir <- file.path("results", "ppnr_presentation_candidates")
funding <- read.csv(file.path(outdir, "fed_funding_sensitivity_paths.csv"))
errors <- read.csv(file.path(outdir, "training_forecasts.csv"))
colors <- c("#414A57", "#2467AA", "#B55E2B")
ink <- "#192435"
muted <- "#536171"

draw_panel <- function(values, x_labels, title, units,
                       include = numeric(0)) {
  plot(seq_along(x_labels), values[[1L]], type = "n", xaxt = "n",
       ylim = range(0, unlist(values), include), xlab = "", ylab = "",
       bty = "n", cex.axis = .85, col.axis = muted, las = 1)
  abline(h = axTicks(2), col = "#E6EBF0")
  axis(1, at = seq_along(x_labels), labels = x_labels, tick = FALSE,
       col.axis = muted, cex.axis = .72)
  title(main = title, adj = 0, cex.main = 1.08, col.main = ink, line = 1)
  mtext(units, side = 2, line = 2.65, col = muted, cex = .84)
  for (i in seq_along(values)) {
    lines(seq_along(x_labels), values[[i]], type = "o", lwd = 2.5,
          pch = 16, cex = .65, col = colors[i])
  }
  invisible(NULL)
}

plot_funding <- function() {
  old <- par(mfrow = c(1, 2), mar = c(4, 4.3, 3, 1.2), oma = c(2.5, .25, 3, .25))
  on.exit(par(old))
  models <- c("One-factor expense", "Short - faster", "Short - slower")
  labels <- c("One-factor expense", "Split funding, faster", "Split funding, slower")
  paths <- lapply(models, function(m) subset(funding, Scenario == "Severely adverse" &
                                               Funding_Model == m))
  quarters <- paths[[1L]]$Quarter
  stopifnot(length(quarters) == 9L, all(vapply(paths, function(x)
    identical(x$Quarter, quarters), logical(1))))
  draw_panel(lapply(paths, `[[`, "IE"), quarters,
             "Quarterly interest expense", "USD billions")
  draw_panel(lapply(paths, `[[`, "Cumulative_PPNR"), quarters,
             "Cumulative PPNR", "USD billions", include = 27)
  points(9, 27, pch = 23, cex = 1.6, lwd = 1.5, col = ink, bg = "white")
  text(8.8, 27, "Fed $27bn", pos = 2, col = ink, cex = .8)
  mtext("Morgan Stanley | Fed 2025 severely adverse scenario", side = 3,
        outer = TRUE, adj = .027, line = .95, cex = 1.3, font = 2, col = ink)
  mtext("Only the interest expense model changes. The Fed marker is its published nine-quarter total.",
        side = 1, outer = TRUE, adj = .027, line = .25, col = muted, cex = .85)
  # Place a common legend in the whitespace at the top of the first panel.
  par(mfg = c(1, 1))
  legend("topright", legend = labels, col = colors, lwd = 2.5, pch = 16,
         pt.cex = .65, cex = .78, bty = "n", text.col = ink)
}

plot_training <- function() {
  old <- par(mfrow = c(1, 2), mar = c(4, 4.3, 3, 1.2), oma = c(2.5, .25, 3, .25))
  on.exit(par(old))
  models <- c("Last observed PPNR", "Direct NII AR", "Direct NII macro")
  labels <- c("Last observed PPNR", "Direct net interest income (AR)", "Direct net interest income + rates")
  origin <- sort(unique(errors$Origin))
  subsets <- list("All 20 training origins" = origin,
                  "Later seven training origins" = tail(origin, 7L))
  for (set in names(subsets)) {
    mape <- lapply(models, function(m) {
      x <- errors[errors$Origin %in% subsets[[set]] & errors$Model == m &
                    errors$Macro_Method == "Anchored", ]
      by_horizon <- tapply(100 * abs(x$Forecast_PPNR - x$Actual_PPNR) / abs(x$Actual_PPNR),
                           x$Horizon, mean)
      stopifnot(length(by_horizon) == 9L, all(is.finite(by_horizon)))
      by_horizon
    })
    draw_panel(mape, 1:9, set, "PPNR MAPE (%)", include = 25)
    abline(h = 25, lty = 2L, col = "#8592A4")
    mtext("Quarters ahead", side = 1, line = 2.1, col = muted, cex = .85)
    if (set == names(subsets)[1L]) {
      legend("topleft", legend = labels, col = colors, lwd = 2.5, pch = 16,
             pt.cex = .65, cex = .76, bty = "n", text.col = ink)
    }
  }
  mtext("Nine-quarter PPNR errors by horizon", side = 3, outer = TRUE,
        adj = .027, line = .95, cex = 1.3, font = 2, col = ink)
  mtext("32-quarter estimation windows. Dashed line shows the 25% target. Later origins are a subset of training.",
        side = 1, outer = TRUE, adj = .027, line = .25, col = muted, cex = .85)
}

save_plot <- function(name, draw) {
  png(file.path(outdir, name), width = 1500, height = 680, res = 135, bg = "white")
  on.exit(dev.off())
  draw()
}

save_plot("fed_funding_sensitivity.png", plot_funding)
save_plot("training_horizon_mape.png", plot_training)
if (interactive()) {
  plot_training()
  plot_funding()
}

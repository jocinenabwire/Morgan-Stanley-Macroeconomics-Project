# Plot horizon-specific PPNR error from the origin-only OLS component champions.

result_dir <- file.path("results", "ols_origin_only_stage2_expanded_20261121")
accuracy <- read.csv(file.path(result_dir, "ppnr_best_components_mape_by_horizon.csv"))
overall <- read.csv(file.path(result_dir, "ppnr_best_components_summary.csv"))
plot_file <- file.path(result_dir, "ppnr_origin_only_ols_training_mape_by_horizon.png")

png(plot_file, width = 1800, height = 1150, res = 170)
par(mar = c(5.2, 5.4, 4.4, 1.5), cex = 1.2)
plot(
  accuracy$Horizon,
  accuracy$Mean_MAPE_pct,
  type = "n",
  pch = 19,
  lwd = 3,
  col = "#2457A6",
  xaxt = "n",
  xlim = c(1, 9),
  ylim = c(0, 75),
  xlab = "Forecast horizon (quarters ahead)",
  ylab = "Mean absolute percentage error (%)",
  main = "PPNR from origin-only OLS component forecasts",
  sub = sprintf(
    "Training only: %d rolling origins, W32, H9; component winners selected separately",
    overall$Origins[1L]
  )
)
axis(1, at = 1:9, labels = 1:9)
grid(col = "grey88", lty = "dotted")
abline(h = 25, col = "#9A3B2F", lty = 2, lwd = 2)
lines(accuracy$Horizon, accuracy$Mean_MAPE_pct, type = "o", pch = 19,
      lwd = 3, col = "#2457A6")
legend("topleft", legend = c("PPNR mean MAPE", "25% reference"),
       col = c("#2457A6", "#9A3B2F"), lty = c(1, 2), pch = c(19, NA),
       lwd = c(3, 2), bty = "n")
dev.off()

message("Saved: ", plot_file)

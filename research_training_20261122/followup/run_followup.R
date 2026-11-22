# Execute from the repository root, including in a copy without holdout files.
root <- "research_training_20261122"
followup <- file.path(root, "followup")
scripts <- c(file.path(root, "run_cycle_and_repricing.R"), file.path(followup, c(
  "run_direct.R", "run_net_interest.R", "run_operating_margin.R", "evaluate_stability.R",
  "run_gdp_vintage_check.R", "prepare_frozen_forecasts.R",
  "check_estimation_windows.R", "check_scenario_response.R", "check_gdp_sign.R",
  "check_fee_asset_bridge.R", "test_revenue_lines.R", "run_fed_2025_sensitivity.R",
  "check_reporting_delay.R", "check_alfred_controls.R", "estimate_error_bands.R", "test_interest_buckets.R",
  "test_repricing_dynamics.R", "check_sec_interest_bridge.R",
  "test_compensation_adjustment.R", "run_fed_2026_followup.R",
  "check_frozen_stability.R", "test_balance_evolution.R", "check_spf_yield_curve.R",
  "check_reported_rate_exposures.R", "plot_followup.R"
)))
stopifnot(all(file.exists(scripts)))
for (script in scripts) {
  message("Running ", script)
  code <- system2(file.path(R.home("bin"), "Rscript"), c("--vanilla", shQuote(script)))
  if (code != 0L) stop("Run failed: ", script, " (status ", code, ")")
}

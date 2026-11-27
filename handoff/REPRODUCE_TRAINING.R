# Run from the extracted handoff folder using Rscript --vanilla REPRODUCE_TRAINING.R.
# Each script runs in a fresh R session and writes to the bundled results folders.
scripts <- c(
  "Run_PPNR_noninterest_index_growth.R",
  "Run_PPNR_training_origin_weights.R",
  "Run_PPNR_revenue_cycles_training.R",
  "Plot_PPNR_revenue_cycles_training.R",
  "Run_PPNR_component_output_gaps_training.R",
  "Plot_PPNR_component_output_gaps_training.R",
  "Run_PPNR_noninterest_cycle_combinations_training.R",
  "Plot_PPNR_noninterest_cycle_combinations_training.R",
  "Run_frozen_PPNR_noninterest_income_training.R",
  "Run_frozen_NIR_GDP_gap_training.R",
  "Plot_frozen_NIR_GDP_gap_training.R"
)

if (!all(file.exists(scripts))) {
  stop("Set the working directory to the extracted handoff folder.")
}

rscript <- file.path(R.home("bin"), "Rscript")
for (script in scripts) {
  message("Running ", script)
  status <- system2(rscript, c("--vanilla", shQuote(script)))
  if (status != 0L) {
    stop(sprintf("%s exited with status %s.", script, status))
  }
}

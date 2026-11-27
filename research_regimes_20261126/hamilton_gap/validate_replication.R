# Code validation only (PREREGISTRATION.md section 10). No candidate is scored here.
source("/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/research_regimes_20261126/hamilton_gap/hamilton_gap_lib.R")

saved <- read.csv(file.path(proj_dir, "research_training_20261122/followup/alfred_control_forecasts.csv"), check.names = FALSE)
saved <- saved[saved$Model == "As-of credit and labor", ]
stopifnot(nrow(saved) == 180L)

origins <- 34:53
rows_out <- list()
for (o in origins) {
  target_dates <- date[o + seq_len(horizon)]
  r <- run_origin(o, target_dates)
  s <- saved[saved$Origin == q[o], ]
  s <- s[order(s$Lead), ]
  # 10.1 F's NIR and PPNR against saved F forecasts.
  nir_F <- r$frozen$Forecast$NIR
  ppnr_F <- r$frozen$Forecast$II - r$frozen$Forecast$IE + r$frozen$Forecast$NIR - r$frozen$Forecast$NIE
  d_nir <- max(abs(nir_F - s$NIR))
  d_ppnr <- max(abs(ppnr_F - s$PPNR))
  # Slot identity: project's GDP-gap average equals precompute's NIR.
  d_slot <- max(abs(r$proj_rev$Forecasts[["GDP gap average"]] - nir_F))
  # 10.2 S1 (lag-1 gap) equals the project's Hamilton-only equation.
  d_ham <- max(abs(r$nir_hat$S1 - r$proj_rev$Forecasts[["Hamilton"]]))
  # 10.4 identity in the training file, for the target quarters.
  tg <- o + seq_len(horizon)
  ident <- max(abs(train$PPNR[tg] / 1e6 - (bank$II[tg] - bank$IE[tg] + bank$NIR[tg] - bank$NIE[tg])))
  rows_out[[as.character(o)]] <- data.frame(origin = q[o], nir_vs_saved_F = d_nir, ppnr_vs_saved_F = d_ppnr,
                                            slot_vs_precompute = d_slot, S1_vs_project_Hamilton = d_ham,
                                            ppnr_identity_train = ident,
                                            gap_source_lead1 = r$gap$source[r$p_o + 1L])
}
res <- do.call(rbind, rows_out)
print(res, digits = 3)
cat("\nMax over origins:\n")
print(sapply(res[, 2:6], max), digits = 3)
stopifnot(max(res$nir_vs_saved_F) < 1e-6, max(res$ppnr_vs_saved_F) < 1e-6,
          max(res$slot_vs_precompute) < 1e-8, max(res$S1_vs_project_Hamilton) < 1e-8,
          max(res$ppnr_identity_train) < 1e-6)
cat("\nAll validation checks passed.\n")

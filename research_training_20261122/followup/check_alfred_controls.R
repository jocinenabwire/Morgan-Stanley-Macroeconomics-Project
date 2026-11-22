# Compare historical macro snapshots with the existing revised controls.
source("research_training_20261122/followup/origin_model.R")
source(file.path(out, "alfred_control_inputs.R"))

estimate <- function(o) {
  targets <- o + 1:9
  ex_post <- controls[seq_len(o), ]
  current <- quarterly_controls(o)
  credit_only <- ex_post
  credit_only$Credit <- current$Credit
  labor_only <- ex_post
  labor_only[c("Vacancies", "Wages")] <- current[c("Vacancies", "Wages")]
  alternatives <- list("Revised credit and labor" = ex_post, "As-of credit only" = credit_only,
                       "As-of labor only" = labor_only, "As-of credit and labor" = current)
  do.call(rbind, lapply(names(alternatives), function(id) {
    x <- precompute(o, date[targets], origin_controls = alternatives[[id]])$Forecast
    ppnr <- with(x, II - IE + NIR - NIE)
    data.frame(Model = id, Origin = q[o], Target = q[targets], Lead = 1:9,
               NIR = x$NIR, NIR_actual = bank$NIR[targets], PPNR = ppnr, PPNR_actual = train$PPNR[targets] / 1e6)
  }))
}
f <- do.call(rbind, lapply(34:53, estimate))
stopifnot(nrow(f) == 20L * 9L * 4L, max(f$Target) == "2024 Q2", all(is.finite(f$PPNR)))
score <- function(x, scope) do.call(rbind, lapply(split(x, x$Model), function(d) {
  data.frame(Scope = scope, Model = d$Model[1L], Cells = nrow(d),
             NIR_MAPE = 100 * mean(abs(d$NIR / d$NIR_actual - 1)),
             NIR_MAE = mean(abs(d$NIR - d$NIR_actual)),
             PPNR_MAPE = 100 * mean(abs(d$PPNR / d$PPNR_actual - 1)),
             PPNR_MAE = mean(abs(d$PPNR - d$PPNR_actual)))
}))
scores <- rbind(score(f, "All 20"), score(subset(f, Origin >= "2020 Q3"), "Late seven"),
                score(subset(f, Lead >= 7L), "All 20 Q7–9"),
                score(subset(f, Lead >= 7L & Origin >= "2020 Q3"), "Late seven Q7–9"))
revision <- do.call(rbind, lapply(c(34:53, 62L), function(o) {
  a <- quarterly_controls(o)[o - 1L, ]
  d <- controls[o - 1L, ]
  data.frame(Origin = q[o], Indicator = names(a), Vintage = as.numeric(a),
             Revised = as.numeric(d), Difference = as.numeric(a - d))
}))
write.csv(f, file.path(out, "alfred_control_forecasts.csv"), row.names = FALSE)
write.csv(scores, file.path(out, "alfred_control_scores.csv"), row.names = FALSE)
write.csv(revision, file.path(out, "alfred_latest_control_revisions.csv"), row.names = FALSE)
print(scores, digits = 5, row.names = FALSE)


# Freeze an additional macro-vintage challenger and verify it against this
# rolling replay. Actual Y-9C numbers after 2024 Q2 remain out of the pipeline.
o <- nrow(bank)
targets <- seq(as.Date("2024-10-01"), by = "quarter", length.out = 9L) - 1L
point <- precompute(o, targets, origin_controls = quarterly_controls(o))$Forecast
reference <- precompute(o, targets)$Forecast
paired <- rbind(data.frame(Model = "GDP, credit and labor vintages", point),
                data.frame(Model = "GDP vintages only", reference),
                data.frame(Model = "Carry-forward components", Date = targets, bank[rep(o, 9L), ]))
stopifnot(nrow(paired) == 27L, all(as.matrix(paired[names(bank)]) > 0))
write.csv(paired, file.path(out, "frozen_macro_vintage_forecasts_2024Q2.csv"), row.names = FALSE)
totals <- aggregate(paired[names(bank)], list(Model = paired$Model), sum)
totals$NII <- with(totals, II - IE)
totals$PPNR <- with(totals, NII + NIR - NIE)
write.csv(totals, file.path(out, "frozen_macro_vintage_totals.csv"), row.names = FALSE)
print(totals, digits = 6, row.names = FALSE)

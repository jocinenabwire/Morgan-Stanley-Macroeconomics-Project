# Nine-quarter holdout PPNR forecast

This output forecasts 2024 Q3–2026 Q3 using two W32 VAR models selected from the training-only rolling evaluation.
Both VARs are re-estimated on the last 32 training quarters ending 2024 Q2. The holdout outcomes are read only after the forecasts are produced, to score and graph them.
The interest pair forecasts II and IE with a VAR(2) containing changes in the term spread and BBB spread. The non-interest pair forecasts NIR and NIE with a VAR(3) containing the 10-year yield change.
The final PPNR forecast is assembled using II - IE + NIR - NIE. This is a component-wise VAR composite, not one jointly estimated four-component VAR; the two pairs forecast their macro paths separately.
The macro Actual input ends at 2024 Q4. No missing test-period macro observations were searched for or filled; the selected VARs forecast their included macro variables recursively.
The full component and PPNR forecasts, holdout comparisons, and percentage errors are in ppnr_9q_holdout_component_and_total_forecasts.csv. Overall holdout metrics are in ppnr_9q_holdout_summary.csv.
The chart is ppnr_9q_holdout_actual_vs_forecast.png. The chart labels show absolute percentage error for each holdout quarter.
A model selected from training remains fixed for this single holdout; no holdout-based model selection or refitting was performed.

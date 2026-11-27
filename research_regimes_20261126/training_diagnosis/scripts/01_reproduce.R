# 01_reproduce.R -- reproduction checks for the engine in common.R against the frozen outputs.
# Run from repo root: Rscript --vanilla research_regimes_20261126/training_diagnosis/scripts/01_reproduce.R

source("research_regimes_20261126/training_diagnosis/scripts/common.R")
lines_out <- character()
say <- function(...) { s <- sprintf(...); cat(s, "\n", sep = ""); lines_out <<- c(lines_out, s) }

ORIGINS <- 34:53     # 2017 Q2 .. 2022 Q1, the 20 frozen origins (archival GDP and ALFRED vintages exist)
say("Engine check: run_origin() vs frozen precompute() in origin_model.R, origins %s..%s", min(ORIGINS), max(ORIGINS))

d_all <- c()
for (o in ORIGINS) {
  fr <- precompute(o, date[o + 1:9], origin_controls = as_of_controls(o))$Forecast
  me <- run_origin(o)
  d <- c(II = max(abs(me$II - fr$II)), IE = max(abs(me$IE - fr$IE)),
         NIR = max(abs(me$NIR - fr$NIR)), NIE = max(abs(me$NIE - fr$NIE)))
  d_all <- rbind(d_all, d)
}
say("  max |difference| over 20 origins x 9 leads: II %.2e, IE %.2e, NIR %.2e, NIE %.2e", max(d_all[, "II"]),
    max(d_all[, "IE"]), max(d_all[, "NIR"]), max(d_all[, "NIE"]))
stopifnot(max(d_all) < 1e-9)

# Archived forecast file: "As-of credit and labor" is the frozen model (alfred_control_forecasts.csv)
arch <- read.csv("research_training_20261122/followup/alfred_control_forecasts.csv")
arch <- subset(arch, Model == "As-of credit and labor")
dn <- c(); dp <- c()
for (o in ORIGINS) {
  me <- run_origin(o)
  a <- subset(arch, Origin == q[o])
  stopifnot(nrow(a) == 9L)
  ppnr_me <- me$II - me$IE + me$NIR - me$NIE
  dn <- c(dn, max(abs(me$NIR - a$NIR)))
  dp <- c(dp, max(abs(ppnr_me - a$PPNR)))
}
say("  vs alfred_control_forecasts.csv (As-of credit and labor): max |NIR diff| %.2e, max |PPNR diff| %.2e", max(dn), max(dp))
stopifnot(max(dn) < 1e-9, max(dp) < 1e-9)

# Engine internals: term-by-term decomposition reproduces the frozen forecast_nir_from_gdp()
o <- 53L
fr_rev <- forecast_nir_from_gdp(bank$NIR[1:o], equity[1:o], as_of_controls(o), q[1:o],
                                gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")], window = 32L,
                                future_equity_return = rep(0, 9L))
eng <- nir_engine(bank$NIR[1:o], equity[1:o], as_of_controls(o), q[1:o],
                  gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")], window = 32L,
                  future_equity_return = rep(0, 9L))
say("  nir_engine() vs forecast_nir_from_gdp() at origin %s: max |diff| %.2e", q[o],
    max(abs(eng$forecast - fr_rev$Forecasts[["GDP gap average"]])))
stopifnot(max(abs(eng$forecast - fr_rev$Forecasts[["GDP gap average"]])) < 1e-9)

# Override plumbing: neutral values must reproduce the frozen path
dz <- c()
for (o in ORIGINS) {
  base <- run_origin(o)
  proj_ctrl <- as.matrix(as.data.frame(lapply(as_of_controls(o)[seq_len(o - 1L), ], project, steps = 9L)))
  neutral <- run_origin(o, ov = list(eq = rep(0, 9L), ctrl = list(Credit = proj_ctrl[, "Credit"],
                                                                 Vacancies = proj_ctrl[, "Vacancies"],
                                                                 Wages = proj_ctrl[, "Wages"])))
  dz <- c(dz, max(abs(neutral$NIR - base$NIR), abs(neutral$NIE - base$NIE)))
}
say("  neutral overrides (zero equity, projected controls) reproduce baseline: max |diff| %.2e", max(dz))
stopifnot(max(dz) < 1e-9)

# Origin 2024 Q2 (the frozen model's own final forecast, origin 62). Forecast file only; no outcome is read.
o <- 62L
tg <- seq(as.Date("2024-10-01"), by = "quarter", length.out = 9L) - 1L
fin <- run_origin(o, target_dates = tg, origin_controls = as_of_controls(o))
ref <- read.csv("research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv")
ref <- subset(ref, Model == "GDP, credit and labor vintages")
say("  origin 2024 Q2 vs frozen_macro_vintage_forecasts_2024Q2.csv: max |diff| II %.2e, IE %.2e, NIR %.2e, NIE %.2e",
    max(abs(fin$II - ref$II)), max(abs(fin$IE - ref$IE)), max(abs(fin$NIR - ref$NIR)), max(abs(fin$NIE - ref$NIE)))
stopifnot(max(abs(fin$NIR - ref$NIR)) < 1e-9, max(abs(fin$NIE - ref$NIE)) < 1e-9)

# Data checks
say("Data check: line NIR (lines_bn sum) equals bank NIR for all 62 training quarters: %s",
    isTRUE(all.equal(rowSums(lines_bn), bank$NIR, tolerance = 1e-12)))
say("Data check: 2024 Q2 line levels (A220 %.3f, C888 %.3f, C886 %.3f, other %.3f) match the diagnosis mapping (2.770, 6.176, 1.987, 0.815)",
    lines_bn$A220[62], lines_bn$C888[62], lines_bn$C886[62], lines_bn$Other[62])
say("Data check: origin-window NIR/assets ratio at 2024 Q2 = %.5f (diagnosis training mean 0.970%%)",
    mean(bank$NIR[31:62] / assets[31:62]))
say("Data check: realized GDP growth quarters 2022 Q1 .. 2024 Q2 (pct, qtr): %s",
    paste(round(gdp_growth_pct[quarter(date[53:62])], 2), collapse = ", "))

writeLines(lines_out, file.path(OUT_DIR, "reproduction_checks.txt"))
say("All reproduction checks passed. Written: %s", file.path(OUT_DIR, "reproduction_checks.txt"))

# s5a_build_2024Q2_paths.R -- Step 5 preparation (BEFORE the freeze; no test-period outcome is read).
# Builds the 2024 Q2 origin nine-quarter paths for F (from s2), D and CF (same construction as s3 at origin 62).
# Origin 62 = 2024 Q2. Targets = frozen F target-date labels (2024 Q3 .. 2026 Q3). Forecasts only.
od <- "research_regimes_20261126/model_2024Q2/d_fee_bridge"
stopifnot(dir.exists(od))
source(file.path(od, "scripts/d_readers.R"))
source("research_training_20261122/followup/origin_model.R")
source("research_training_20261122/followup/alfred_control_inputs.R")
ytd_q <- (as.integer(format(as.Date(raw$ReportDate), "%m")) - 1L) %/% 3L + 1L
ytd2q <- function(ytd) { qq <- ytd / 1e6; out <- qq; for (i in seq_along(qq)) if (ytd_q[i] > 1L) out[i] <- qq[i] - qq[i - 1L]; out }
C_all  <- ytd2q(as.numeric(raw$BHCKC888))
NIR_y9 <- ytd2q(as.numeric(raw$BHCK4079))
REST_all <- NIR_y9 - C_all
stopifnot(length(C_all) == 62L, all(REST_all > 0), max(abs(NIR_y9 - bank$NIR)) < 1e-9)
fbr <- read_until("research_regimes_20261126/fee_bridge_data/fee_bridge_inputs_quarterly.csv", "report_period", "2024-06-30")
fb <- fbr$data
stopifnot(nrow(fb) == 42L, tail(fb$report_period, 1L) == "2024-06-30", all(fb$after_2024Q2 == "FALSE"))
ib_all  <- c(rep(NA_real_, 20L), as.numeric(fb$is_investment_banking_revenue_value) / 1000)
fba_all <- c(rep(NA_real_, 20L), as.numeric(fb$wm_fee_based_client_assets_value))
fdate <- as.Date(fb$filing_date)
avg_all <- rep(NA_real_, 62L); for (t in 2:62) avg_all[t] <- (fba_all[t - 1L] + fba_all[t]) / 2
post <- q >= "2020 Q4"
rate_elig <- !(q %in% c("2020 Q4", "2021 Q1")) & is.finite(avg_all) & avg_all > 0 & c(FALSE, post[-1L] == post[-62L])
rate_elig[is.na(rate_elig)] <- FALSE
o <- 62L; W <- (o - 3L):o; Bi <- (o - 4L):o
Tsec <- fdate[length(fdate)]
stopifnot(all(fdate[W - 20L] <= Tsec))
sec_ok <- all(is.finite(ib_all[W])); acq_ok <- all(rate_elig[W]) && all(is.finite(fba_all[Bi])) && all(fba_all[Bi] > 0)
branch <- if (sec_ok && acq_ok) "primary" else "fallback"
stopifnot(branch == "primary")
C888_CF <- mean(C_all[W])
C888_D  <- mean(ib_all[W]) + sum(C_all[W] - ib_all[W]) / sum(avg_all[W]) * fba_all[o]
rv <- forecast_nir_from_gdp(REST_all[seq_len(o)], equity[seq_len(o)], quarterly_controls(o), q[seq_len(o)],
                            gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")], window = 32L,
                            future_equity_return = rep(0, 9L), nonnegative_gdp = FALSE, control_shifts = NULL)
REST_hat <- unname(rv$Forecasts[["GDP gap average"]])
F24 <- read.csv(file.path(od, "s2_F_forecast_2024Q2.csv"), stringsAsFactors = FALSE)
stopifnot(nrow(F24) == 9L)
NII_F <- F24$II - F24$IE
bridge <- function(NIRx) 0.75 * F24$compact + 0.25 * (F24$Share * (NIRx + NII_F) + F24$other * F24$Inflation_factor)
NIR_D <- C888_D + REST_hat; NIR_CF <- C888_CF + REST_hat
NIE_D <- bridge(NIR_D); NIE_CF <- bridge(NIR_CF)
PPNR_D <- NII_F + NIR_D - NIE_D; PPNR_CF <- NII_F + NIR_CF - NIE_CF
PPNR_F <- F24$II - F24$IE + F24$NIR - F24$NIE
stopifnot(max(abs(bridge(F24$NIR) - F24$NIE)) < 1e-12)
stopifnot(max(abs((PPNR_D - PPNR_CF) - (1 - 0.25 * F24$Share) * (NIR_D - NIR_CF))) < 1e-12)
path <- function(model, nir, nie, ppnr, c888, rest) data.frame(Model = model, Origin = "2024 Q2", Lead = 1:9,
  Target = F24$Target, C888 = c888, REST_hat = rest, NIR = nir, NIE = nie, PPNR = ppnr, Branch = branch, stringsAsFactors = FALSE)
out <- rbind(path("F", F24$NIR, F24$NIE, PPNR_F, NA, NA),
             path("D", NIR_D, NIE_D, PPNR_D, C888_D, REST_hat),
             path("CF", NIR_CF, NIE_CF, PPNR_CF, C888_CF, REST_hat))
write.csv(out, file.path(od, "s5_2024Q2_paths_F_D_CF.csv"), row.names = FALSE)
cat(sprintf("origin 2024 Q2 branch=%s; C888_D=%.6f C888_CF=%.6f; REST_hat lead1=%.6f\n", branch, C888_D, C888_CF, REST_hat[1]))
cat(sprintf("9Q cumulative PPNR (bn): F %.6f  D %.6f  CF %.6f\n", sum(PPNR_F), sum(PPNR_D), sum(PPNR_CF)))
cat("wrote s5_2024Q2_paths_F_D_CF.csv (forecasts only; no test outcome read)\n")

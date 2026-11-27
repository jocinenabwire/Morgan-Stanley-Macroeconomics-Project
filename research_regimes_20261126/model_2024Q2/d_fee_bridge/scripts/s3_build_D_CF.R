# s3_build_D_CF.R -- Step 3 of SPEC_D_FINAL.md (sections 3, 5-10). Training origins 34..53 only.
# Builds C888_D, C888_CF, REST_hat (F's NIR machinery on REST), NIR_D, NIR_CF, NIE_D, NIE_CF, PPNR_D, PPNR_CF.
# F's compact path, share, other cost, inflation factor and NII are taken from F's saved cells (step 2),
# which were reproduced in s2. Run from repository root.
od <- "research_regimes_20261126/model_2024Q2/d_fee_bridge"
stopifnot(dir.exists(od))
log_lines <- character()
say <- function(...) { l <- paste0(...); log_lines <<- c(log_lines, l); cat(l, "\n", sep = "") }
source(file.path(od, "scripts/d_readers.R"))
source("research_training_20261122/followup/origin_model.R")
source("research_training_20261122/followup/alfred_control_inputs.R")

# ---- 1. Y-9C quarterly series (training 62 quarters 2009Q1..2024Q2), YTD -> quarterly, USD bn --------
ytd_q <- (as.integer(format(as.Date(raw$ReportDate), "%m")) - 1L) %/% 3L + 1L
ytd2q <- function(ytd) { qq <- ytd / 1e6; out <- qq; for (i in seq_along(qq)) if (ytd_q[i] > 1L) out[i] <- qq[i] - qq[i - 1L]; out }
C_all   <- ytd2q(as.numeric(raw$BHCKC888))     # C888 (BHCKC888), USD bn per quarter
NIR_y9  <- ytd2q(as.numeric(raw$BHCK4079))     # total noninterest income (BHCK4079), USD bn per quarter
stopifnot(length(C_all) == 62L, identical(q, quarter(as.Date(raw$ReportDate))))
say(sprintf("S3 NIR from BHCK4079 vs training 'Total noninterest income': max |diff| = %.3g bn", max(abs(NIR_y9 - bank$NIR))))
stopifnot(max(abs(NIR_y9 - bank$NIR)) < 1e-9)
REST_all <- NIR_y9 - C_all                    # REST_q = NIR_q - C_q (Y-9C only)
say(sprintf("S3 REST_q = NIR - C888: min %.4f bn over 62 quarters (must be > 0); all positive: %s", min(REST_all), all(REST_all > 0)))
stopifnot(all(is.finite(C_all)), all(REST_all > 0))

# ---- 2. SEC IS IB and WM fee-based assets (bounded read through 2024 Q2) --------------------------
fbr <- read_until("research_regimes_20261126/fee_bridge_data/fee_bridge_inputs_quarterly.csv", "report_period", "2024-06-30")
fb <- fbr$data
stopifnot(nrow(fb) == 42L, tail(fb$report_period, 1L) == "2024-06-30", all(fb$after_2024Q2 == "FALSE"))
stopifnot(identical(tail(q, 42L), fb$quarter))
ib_all  <- c(rep(NA_real_, 20L), as.numeric(fb$is_investment_banking_revenue_value) / 1000)   # USD bn, training index
fba_all <- c(rep(NA_real_, 20L), as.numeric(fb$wm_fee_based_client_assets_value))            # USD bn
fdate   <- as.Date(fb$filing_date)
say("S3 fee-bridge read through 2024-06-30: 42 records; training index t = fee row + 20")

# AVG_q = (FBA_{q-1} + FBA_q)/2 (USD bn); rate-eligibility per SPEC_D_FINAL 6-7
avg_all <- rep(NA_real_, 62L)
for (t in 2:62) avg_all[t] <- (fba_all[t - 1L] + fba_all[t]) / 2
post <- q >= "2020 Q4"
rate_elig <- !(q %in% c("2020 Q4", "2021 Q1")) & is.finite(avg_all) & avg_all > 0 &
             c(FALSE, post[-1L] == post[-62L])
rate_elig[is.na(rate_elig)] <- FALSE

# ---- 3. Origin-level construction ------------------------------------------------------------------
s1 <- read.csv(file.path(od, "s1_cutoff_log_origins.csv"), stringsAsFactors = FALSE)
F_cells <- read.csv(file.path(od, "s2_F_cells_180.csv"), stringsAsFactors = FALSE)
origins <- 34:53
stopifnot(identical(q[origins], s1$Origin))

vintage_for <- function(o) {
  v <- gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")]
  stopifnot(nrow(v) >= 120L, tail(v$Quarter, 1L) == q[o - 1L])
  v
}

rows <- list(); origin_rows <- list()
for (o in origins) {
  W <- (o - 3L):o; Bi <- (o - 4L):o
  # branch: primary iff all four W quarters are SEC-admissible & rate-eligible with five finite positive balances
  sec_ok <- all(is.finite(ib_all[W]))
  acq_ok <- all(rate_elig[W]) && all(is.finite(fba_all[Bi])) && all(fba_all[Bi] > 0)
  branch <- if (sec_ok && acq_ok) "primary" else "fallback"
  s1row <- s1[s1$Origin == q[o], ]
  stopifnot(s1row$Branch == branch)
  # C888 for CF (all four must be finite)
  stopifnot(all(is.finite(C_all[W])))
  C888_CF <- mean(C_all[W])
  if (branch == "primary") {
    C888_D <- mean(ib_all[W]) + sum(C_all[W] - ib_all[W]) / sum(avg_all[W]) * fba_all[o]
    ident_ok <- abs((C888_D - C888_CF) - mean(C_all[W] - ib_all[W]) * (fba_all[o] / mean(avg_all[W]) - 1)) < 1e-12
    stopifnot(ident_ok)
  } else {
    C888_D <- mean(C_all[W])            # fallback: constructed independently of the CF object
    stopifnot(identical(C888_D, C888_CF))
  }
  stopifnot(is.finite(C888_D), is.finite(C888_CF))
  # REST forecast: F's NIR machinery with income = REST (N1 pattern, nni_direct_test/scripts/nni_n1_functions.R)
  known <- seq_len(o)
  rv <- forecast_nir_from_gdp(REST_all[known], equity[known], quarterly_controls(o), q[known], vintage_for(o),
                              window = 32L, future_equity_return = rep(0, 9L), nonnegative_gdp = FALSE, control_shifts = NULL)
  REST_hat <- unname(rv$Forecasts[["GDP gap average"]])
  stopifnot(length(REST_hat) == 9L, all(is.finite(REST_hat)))
  fc <- F_cells[F_cells$Origin == q[o], ]
  stopifnot(nrow(fc) == 9L, identical(fc$Lead, 1:9))
  h <- 1:9
  NII_F <- fc$II - fc$IE
  # F bridge reconstructed from F's own NIR must reproduce F's NIE (checks the bridge formula)
  NIE_F_rebuilt <- 0.75 * fc$compact + 0.25 * (fc$Share * (fc$NIR + NII_F) + fc$other * fc$Inflation_factor)
  bridge_err <- max(abs(NIE_F_rebuilt - fc$NIE))
  stopifnot(bridge_err < 1e-12)
  NIR_D  <- C888_D  + REST_hat
  NIR_CF <- C888_CF + REST_hat
  bridge <- function(NIRx) 0.75 * fc$compact + 0.25 * (fc$Share * (NIRx + NII_F) + fc$other * fc$Inflation_factor)
  NIE_D  <- bridge(NIR_D)
  NIE_CF <- bridge(NIR_CF)
  PPNR_D  <- NII_F + NIR_D - NIE_D
  PPNR_CF <- NII_F + NIR_CF - NIE_CF
  stopifnot(all(is.finite(c(NIE_D, NIE_CF, PPNR_D, PPNR_CF))))
  pident <- max(abs((PPNR_D - PPNR_CF) - (1 - 0.25 * fc$Share) * (NIR_D - NIR_CF)))
  stopifnot(pident < 1e-12)
  if (branch == "fallback") stopifnot(identical(PPNR_D, PPNR_CF))
  origin_rows[[length(origin_rows) + 1L]] <- data.frame(Origin = q[o], Origin_index = o, Branch = branch,
    C888_D = C888_D, C888_CF = C888_CF, D_minus_CF_C888 = C888_D - C888_CF,
    REST_hat_h1 = REST_hat[1], bridge_check_NIE_F_max_abs = bridge_err, paired_PPNR_identity_max_abs = pident,
    stringsAsFactors = FALSE)
  rows[[length(rows) + 1L]] <- data.frame(
    Origin = q[o], Origin_index = o, Target = fc$Target, Target_index = o + h, Lead = h, Branch = branch,
    Target_year = substr(fc$Target, 1L, 4L),
    C888_D = C888_D, C888_CF = C888_CF, REST_hat = REST_hat, NIR_D = NIR_D, NIR_CF = NIR_CF,
    NIR_F = fc$NIR, NII_F = NII_F, II_F = fc$II, IE_F = fc$IE,
    NIE_D = NIE_D, NIE_CF = NIE_CF, NIE_F = fc$NIE,
    PPNR_D = PPNR_D, PPNR_CF = PPNR_CF, PPNR_F = fc$PPNR_F,
    PPNR_A = fc$PPNR_A, NIE_A = fc$NIE_A, NIR_A = fc$NIR_A, II_A = fc$II_A, IE_A = fc$IE_A,
    C888_A = C_all[o + h], REST_A = REST_all[o + h], Share_F = fc$Share,
    stringsAsFactors = FALSE)
  say(sprintf("S3 origin %s [%s]: C888_D=%.4f C888_CF=%.4f REST_hat(h1)=%.4f bridge_chk=%.2g pident=%.2g",
              q[o], branch, C888_D, C888_CF, REST_hat[1], bridge_err, pident))
}
cells <- do.call(rbind, rows)
origin_tab <- do.call(rbind, origin_rows)
stopifnot(nrow(cells) == 180L, all(is.finite(as.matrix(cells[, c("C888_D", "C888_CF", "NIR_D", "NIR_CF", "NIE_D", "NIE_CF", "PPNR_D", "PPNR_CF")]))))
write.csv(cells, file.path(od, "s3_D_CF_cells_180.csv"), row.names = FALSE)
write.csv(origin_tab, file.path(od, "s3_origin_construction.csv"), row.names = FALSE)
say(sprintf("S3 primary origins: %d; fallback origins: %d; fallback cells D==CF bitwise on PPNR: %s",
            sum(origin_tab$Branch == "primary"), sum(origin_tab$Branch == "fallback"),
            all(cells$PPNR_D[cells$Branch == "fallback"] == cells$PPNR_CF[cells$Branch == "fallback"])))
say(sprintf("S3 max |C888 primary movement| as share of CF level: %.2f%%; mean |movement|: %.2f%%",
            100 * max(abs(origin_tab$D_minus_CF_C888[origin_tab$Branch == "primary"] / origin_tab$C888_CF[origin_tab$Branch == "primary"])),
            100 * mean(abs(origin_tab$D_minus_CF_C888[origin_tab$Branch == "primary"] / origin_tab$C888_CF[origin_tab$Branch == "primary"]))))
writeLines(log_lines, file.path(od, "s3_build_console.txt"))
cat("\nS3 done.\n")

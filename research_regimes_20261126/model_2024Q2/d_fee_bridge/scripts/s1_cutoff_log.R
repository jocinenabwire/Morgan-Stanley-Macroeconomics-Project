# s1_cutoff_log.R -- Step 1 of SPEC_D_FINAL.md (sections 1, 3, 6, 7; firewall section 12).
# Information-cutoff log with BOUNDED readers that stop on the 2024-06-30 row.
# Reads only: fee_bridge_inputs_quarterly.csv and the Y-9C source, each line by line up to the 2024-06-30 row.
# Run from repository root:  Rscript research_regimes_20261126/model_2024Q2/d_fee_bridge/scripts/s1_cutoff_log.R
od <- "research_regimes_20261126/model_2024Q2/d_fee_bridge"
stopifnot(dir.exists(od))
STOP <- "2024-06-30"
log_lines <- character()
say <- function(...) { l <- paste0(...); log_lines <<- c(log_lines, l); cat(l, "\n", sep = "") }

parse_line <- function(s) scan(text = s, what = "", sep = ",", quote = "\"", quiet = TRUE,
                               na.strings = character(0), blank.lines.skip = FALSE, allowEscapes = FALSE)

# Bounded streaming reader: reads ONE CSV record at a time (quoted fields may span physical lines),
# stops on (and includes) the record whose date_field equals stop_value. Nothing after that record is read.
read_until <- function(path, date_field, stop_value) {
  con <- file(path, open = "r"); on.exit(close(con))
  nm <- scan(text = readLines(con, n = 1L), what = "", sep = ",", quiet = TRUE)
  rows <- list(); k <- 0L
  repeat {
    r <- read.table(con, nrows = 1L, sep = ",", quote = "\"", colClasses = "character",
                    na.strings = character(0), comment.char = "", header = FALSE, col.names = nm,
                    check.names = FALSE, stringsAsFactors = FALSE, fill = FALSE)
    if (nrow(r) == 0L) stop("stop value not found before EOF: ", stop_value)
    k <- k + 1L
    rows[[k]] <- r
    if (r[[date_field]] == stop_value) break
  }
  list(data = do.call(rbind, rows), lines_read = k)   # lines_read = number of records consumed
}

# ---- fee-bridge CSV --------------------------------------------------------------------------
fb_path <- "research_regimes_20261126/fee_bridge_data/fee_bridge_inputs_quarterly.csv"
fbr <- read_until(fb_path, "report_period", STOP)
fb <- fbr$data
say("S1 fee-bridge bounded read: records consumed = ", fbr$lines_read, "; rows = ", nrow(fb),
    "; last report_period = ", tail(fb$report_period, 1L), "; last quarter = ", tail(fb$quarter, 1L))
stopifnot(nrow(fb) == 42L, tail(fb$quarter, 1L) == "2024 Q2", tail(fb$report_period, 1L) == STOP,
          all(fb$after_2024Q2 == "FALSE"))
qe <- as.Date(fb$report_period)
qlab <- paste(format(qe, "%Y"), paste0("Q", (as.integer(format(qe, "%m")) - 1L) %/% 3L + 1L))
stopifnot(identical(qlab, fb$quarter), all(diff(qe) > 80 & diff(qe) < 100))
say("S1 fee-bridge: 42 consecutive quarter rows 2014 Q1..2024 Q2; after_2024Q2 = FALSE for all; labels verified")

# ---- Y-9C source (bounded to the same cutoff) ---------------------------------------------------
y9_path <- "y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv"
y9r <- read_until(y9_path, "ReportDate", STOP)
y9 <- y9r$data
say("S1 Y-9C bounded read: records consumed = ", y9r$lines_read, "; rows = ", nrow(y9),
    "; last ReportDate = ", tail(y9$ReportDate, 1L))
stopifnot(nrow(y9) == 62L, tail(y9$ReportDate, 1L) == STOP, all(y9$RSSD_ID == "2162966"))
ye <- as.Date(y9$ReportDate)
ylab <- paste(format(ye, "%Y"), paste0("Q", (as.integer(format(ye, "%m")) - 1L) %/% 3L + 1L))
stopifnot(identical(tail(ylab, 42L), fb$quarter))   # Y-9C starts 2009 Q1; fee-bridge row i = Y-9C row i + 20
Y_OFF <- 20L
say("S1 Y-9C: 62 rows 2009 Q1..2024 Q2, same quarter order as the fee-bridge CSV; RSSD 2162966 for all rows")

# YTD (USD thousands) -> quarterly USD bn; Q1 = YTD, Q2-Q4 = YTD minus prior YTD in same year
ytd_q <- (as.integer(format(ye, "%m")) - 1L) %/% 3L + 1L
ytd_to_q <- function(ytd) {
  qq <- ytd / 1e6; out <- qq
  for (i in seq_along(qq)) if (ytd_q[i] > 1L) out[i] <- qq[i] - qq[i - 1L]
  out
}
c888_q_all <- ytd_to_q(as.numeric(y9$BHCKC888))    # USD bn per quarter, 62 training rows 2009Q1..2024Q2
nir_q_all  <- ytd_to_q(as.numeric(y9$BHCK4079))    # USD bn per quarter
c888_q <- tail(c888_q_all, 42L); nir_q <- tail(nir_q_all, 42L)   # aligned to fee-bridge rows 2014Q1..2024Q2
c888_csv <- as.numeric(fb$fr_y9c_bhckc888_value)  # USD mn
dmax <- max(abs(c888_q * 1000 - c888_csv))
say(sprintf("S1 C888 check: max |Y-9C-derived quarterly C888 (USD mn) - CSV fr_y9c_bhckc888_value| = %.3g", dmax))
stopifnot(dmax < 1e-6)
say(sprintf("S1 quarterly C888 2014Q1-2024Q2 (USD bn): min %.4f max %.4f; quarterly total NIR min %.4f", min(c888_q), max(c888_q), min(nir_q)))
c888_y9 <- c888_q_all   # 62-row vector used below through Y_OFF

# ---- SEC inputs and WM balances with dates ------------------------------------------------------
ib_mn  <- as.numeric(fb$is_investment_banking_revenue_value)  # IS line IB, USD mn
fba_bn <- as.numeric(fb$wm_fee_based_client_assets_value)     # WM fee-based client assets, USD bn
fdate  <- as.Date(fb$filing_date)
is_q4  <- endsWith(fb$quarter, "Q4")
yr     <- substr(fb$quarter, 1L, 4L)
stopifnot(!anyNA(fdate))
# derived Q4 IS IB (10-K annual less Q1-Q3 10-Qs) is dated at the LATEST of its four supporting filings
ib_date <- fdate
for (i in which(is_q4)) ib_date[i] <- max(c(fdate[yr == yr[i] & !is_q4], fdate[i]))
say("S1 Q4 IB dating: latest of same-year Q1-Q3 10-Q dates and the Q4 10-K date; Q4 rows = ", sum(is_q4),
    "; every Q4 date equals its 10-K filing_date: ", all(ib_date[is_q4] == fdate[is_q4]))
stopifnot(all(ib_date[is_q4] == fdate[is_q4]))

# ---- rate eligibility (SPEC_D_FINAL section 6-7) -------------------------------------------------
n <- nrow(fb)
post_close <- fb$quarter >= "2020 Q4"            # E*TRADE closed 2 Oct 2020: first post-close quarter-end 2020 Q4
avg_bn <- c(NA, (head(fba_bn, -1L) + tail(fba_bn, -1L)) / 2)
mid_same_side <- c(NA, post_close[-1L] == post_close[-n])   # midpoint endpoints on the same side of the close
rate_elig <- !(fb$quarter %in% c("2020 Q4", "2021 Q1")) & is.finite(avg_bn) & avg_bn > 0 &
             (!is.na(mid_same_side) & mid_same_side)
rate_elig[is.na(rate_elig)] <- FALSE
say("S1 rate-eligible quarters (2017 Q2..2022 Q1 window span): ",
    paste(fb$quarter[rate_elig & fb$quarter >= "2016 Q3" & fb$quarter <= "2022 Q1"], collapse = "; "))
say("S1 not rate-eligible in that span: ",
    paste(fb$quarter[!rate_elig & fb$quarter >= "2016 Q3" & fb$quarter <= "2022 Q1"], collapse = "; "))

tr_origins <- which(fb$quarter >= "2017 Q2" & fb$quarter <= "2022 Q1")
stopifnot(length(tr_origins) == 20L, all(tr_origins >= 5L))
orig_rows <- list(); sec_rows <- list()
for (i in tr_origins) {
  Tsec <- fdate[i]                                  # T_SEC(o): origin-quarter own 10-Q/10-K filing date
  W  <- (i - 3L):i
  Bi <- (i - 4L):i
  adm_ib <- ib_date[W] <= Tsec
  sec_ok <- all(adm_ib) && all(is.finite(ib_mn[W]))
  adm_bal <- fdate[Bi] <= Tsec
  bal_ok <- all(adm_bal) && all(is.finite(fba_bn[Bi])) && all(fba_bn[Bi] > 0)
  acq_ok <- all(rate_elig[W]) && bal_ok
  branch <- if (sec_ok && acq_ok) "primary" else "fallback"
  reason <- if (branch == "primary") "" else paste(c(if (!sec_ok) "SEC input inadmissible or missing",
                                                    if (!acq_ok) "transition quarter in W or balance failure"), collapse = "; ")
  lead1_in <- Tsec > as.Date(fb$report_period[i]) && Tsec <= as.Date(fb$report_period[i + 1L])
  orig_rows[[length(orig_rows) + 1L]] <- data.frame(
    Origin = fb$quarter[i], T_SEC_date = as.character(Tsec), T_SEC_accession = fb$filing_accession[i],
    T_SEC_url = fb$filing_url[i], T_SEC_in_lead1_calendar_quarter = lead1_in,
    SEC_eligible = sec_ok, ACQ_eligible = acq_ok, C888_all_finite_W = all(is.finite(c888_q_all[W + Y_OFF])),
    Branch = branch, Reason = reason, Y9C_public_date = "unverified",
    Y9C_vintage = "bulk retrieval, no release timestamp", stringsAsFactors = FALSE)
  for (k in seq_along(W)) sec_rows[[length(sec_rows) + 1L]] <- data.frame(
    Origin = fb$quarter[i], Metric = "IS investment banking revenue (USD mn)", Quarter = fb$quarter[W[k]],
    Value = ib_mn[W[k]], Date_used = as.character(ib_date[W[k]]),
    Date_type = if (is_q4[W[k]]) "derived Q4: latest of four supporting filings" else "own 10-Q",
    Filing_accession = fb$filing_accession[W[k]], Admissible = adm_ib[k], stringsAsFactors = FALSE)
  for (k in seq_along(Bi)) sec_rows[[length(sec_rows) + 1L]] <- data.frame(
    Origin = fb$quarter[i], Metric = "WM fee-based client assets (USD bn)", Quarter = fb$quarter[Bi[k]],
    Value = fba_bn[Bi[k]], Date_used = as.character(fdate[Bi[k]]), Date_type = "own filing",
    Filing_accession = fb$filing_accession[Bi[k]], Admissible = adm_bal[k], stringsAsFactors = FALSE)
}
origins_log <- do.call(rbind, orig_rows)
sec_log <- do.call(rbind, sec_rows)
write.csv(origins_log, file.path(od, "s1_cutoff_log_origins.csv"), row.names = FALSE)
write.csv(sec_log, file.path(od, "s1_cutoff_log_sec_inputs.csv"), row.names = FALSE)
say("S1 branch counts over 20 origins: primary = ", sum(origins_log$Branch == "primary"),
    "; fallback = ", sum(origins_log$Branch == "fallback"))
say("S1 fallback origins: ", paste(origins_log$Origin[origins_log$Branch == "fallback"], collapse = "; "))
say("S1 T_SEC(o) inside lead-1 calendar quarter: ", sum(origins_log$T_SEC_in_lead1_calendar_quarter),
    " of 20 origins; actual issue status UNKNOWN (not claimed)")
say("S1 all SEC and balance inputs admissible (date <= T_SEC(o)): ", all(sec_log$Admissible))
stopifnot(all(sec_log$Admissible))
writeLines(log_lines, file.path(od, "s1_cutoff_log_console.txt"))
cat("\nWrote s1_cutoff_log_origins.csv, s1_cutoff_log_sec_inputs.csv, s1_cutoff_log_console.txt\n")

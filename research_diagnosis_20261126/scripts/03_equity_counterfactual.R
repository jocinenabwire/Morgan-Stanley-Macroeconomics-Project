# POST-TEST DIAGNOSIS. Outcome window 2024Q3-2026Q3 already spent; results are hindsight-evaluated.
# Equity counterfactual: fit y_t = a + b*y_{t-1} + c*d_t on the 32 quarters 2016Q3-2024Q2 only, where
#   y_t = 100 * NIR_t / Assets_t (quarter-end assets, Y-9C BHCK2170) and d_t = 100 * dlog(equity index).
# Forecast 2024Q3-2026Q3 under equity paths (flat = random walk, realized) and asset paths (random walk,
# real-time trend, realized). Run: Rscript --vanilla research_diagnosis_20261126/scripts/03_equity_counterfactual.R < /dev/null
OUTD <- "research_diagnosis_20261126"
ms <- read.csv(file.path(OUTD, "derived/ms_quarterly_lines_2009Q1_2026Q3.csv"), stringsAsFactors = FALSE)
eq <- read.csv(file.path(OUTD, "derived/equity_quarterly.csv"), stringsAsFactors = FALSE)
fr <- read.csv("research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv")
fr <- subset(fr, Model == "GDP, credit and labor vintages")
test <- read.csv("data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv", check.names = FALSE)

d <- merge(ms[, c("Quarter", "NIR", "NIR_IB_advisory_AM_C888", "Total_assets_pit", "Comp_salaries")],
           eq[, c("Quarter", "NASDAQ_qend", "DJ_TSM_level")], by = "Quarter")
d <- d[order(match(d$Quarter, ms$Quarter)), ]
d <- d[match(ms$Quarter[ms$Quarter %in% d$Quarter], d$Quarter), ]
d$idx <- seq_len(nrow(d))
qidx <- function(q) d$idx[match(q, d$Quarter)]
train_q <- d$Quarter[d$Quarter >= "2016 Q3" & d$Quarter <= "2024 Q2"]
test_q <- d$Quarter[d$Quarter >= "2024 Q3" & d$Quarter <= "2026 Q3"]
stopifnot(length(train_q) == 32L, length(test_q) == 9L)
# consistency with the approved test split
act_nir <- test[["Total noninterest income"]] / 1e6
stopifnot(max(abs(act_nir - d$NIR[match(test_q, d$Quarter)])) < 1e-6)

A <- d$Total_assets_pit
y_nir <- 100 * d$NIR / A
y_c888 <- 100 * d$NIR_IB_advisory_AM_C888 / A
dl_nd <- c(NA, 100 * diff(log(d$NASDAQ_qend)))
dl_dj <- c(NA, 100 * diff(log(as.numeric(d$DJ_TSM_level))))
# assets growth used by the real-time trend path: mean log growth over the training window
# diff(log(A))[k] is the change from quarter k to k+1, so the change ending at quarter i is element i-1
g_trend <- mean(diff(log(A))[qidx(train_q) - 1L])                              # log units per quarter
A_2024Q2 <- A[qidx("2024 Q2")]

fit_eq <- function(y, dl) {
  ii <- qidx(train_q)
  X <- cbind(1, y[ii - 1L], dl[ii])
  yy <- y[ii]
  beta <- solve(crossprod(X), crossprod(X, yy))
  res <- yy - X %*% beta
  s2 <- sum(res^2) / (length(yy) - 3)
  se <- sqrt(diag(s2 * solve(crossprod(X))))
  list(beta = drop(beta), se = se, r2 = 1 - sum(res^2) / sum((yy - mean(yy))^2), n = length(yy), s = sqrt(s2))
}
forecast_ratio <- function(fit, y_last, dl_path) {
  yprev <- y_last; out <- numeric(length(dl_path))
  for (h in seq_along(dl_path)) {
    yprev <- fit$beta[1] + fit$beta[2] * yprev + fit$beta[3] * dl_path[h]
    out[h] <- yprev
  }
  out
}
A_paths <- list(
  random_walk = rep(A_2024Q2, length(test_q)),                                 # real-time: assets held flat
  trend = A_2024Q2 * exp(cumsum(rep(g_trend, length(test_q)))),                # real-time: 32-quarter trend growth
  realized = A[qidx(test_q)]                                                   # hindsight
)
dl_paths <- list(flat = rep(0, length(test_q)), realized = dl_nd[qidx(test_q)])
dl_paths_dj <- list(flat = rep(0, length(test_q)), realized = dl_dj[qidx(test_q)])

run_block <- function(yvar, dl_all, dlp, label) {
  fit <- fit_eq(yvar, dl_all)
  y_last <- yvar[qidx("2024 Q2")]
  out <- list()
  for (ep in names(dlp)) for (ap in names(A_paths)) {
    yf <- forecast_ratio(fit, y_last, dlp[[ep]])
    out[[paste(ep, ap, sep = " | ")]] <- list(nir = yf * A_paths[[ap]] / 100, eq = ep, assets = ap)
  }
  # benchmark: training-window mean ratio times realized assets (hindsight scale-only check)
  ratio_bar <- mean(yvar[qidx(train_q)])
  out[["benchmark: flat equity, training mean ratio x realized assets (hindsight)"]] <-
    list(nir = ratio_bar * A_paths$realized / 100, eq = "n/a", assets = "realized")
  list(fit = fit, out = out, label = label, ratio_bar = ratio_bar)
}
blk_nd <- run_block(y_nir, dl_nd, dl_paths, "NASDAQ quarter-end, NIR/assets")
blk_dj <- run_block(y_nir, dl_dj, dl_paths_dj, "Fed Dow Jones TSM (frozen model's series), NIR/assets")
blk_c888 <- run_block(y_c888, dl_nd, dl_paths, "NASDAQ quarter-end, C888/assets")

actual <- d$NIR[match(test_q, d$Quarter)]
frozen <- fr$NIR
frozen_act <- fr
cn <- function(blk) sapply(names(blk$out), function(k) sum(blk$out[[k]]$nir))
rows <- list()
add_rows <- function(blk, index_label, ratio_name, actual_vec, with_frozen = TRUE) {
  for (k in names(blk$out)) {
    fc <- blk$out[[k]]$nir
    rt <- !grepl("realized", k) && !grepl("hindsight", k)
    rows[[length(rows) + 1L]] <<- data.frame(Equity_or_ratio = index_label, Ratio = ratio_name,
      Scenario = k, Real_time_usable = ifelse(grepl("hindsight|realized", k), "no (uses realized inputs)", "yes (inputs known at 2024Q2)"),
      Target_quarter = test_q, Forecast_bn = fc, Actual_bn = actual_vec, Error_bn = fc - actual_vec)
  }
  if (with_frozen)
    rows[[length(rows) + 1L]] <<- data.frame(Equity_or_ratio = index_label, Ratio = ratio_name,
      Scenario = "Frozen model: GDP, credit and labor vintages (NIR)", Real_time_usable = "yes",
      Target_quarter = test_q, Forecast_bn = frozen, Actual_bn = actual, Error_bn = frozen - actual)
}
add_rows(blk_nd, "NASDAQ quarter-end", "NIR/assets", actual)
add_rows(blk_dj, "Fed Dow Jones TSM", "NIR/assets", actual)
act_c888 <- d$NIR_IB_advisory_AM_C888[match(test_q, d$Quarter)]
add_rows(blk_c888, "NASDAQ quarter-end", "C888/assets (C888 actual, no frozen comparator)", act_c888, with_frozen = FALSE)
long <- do.call(rbind, rows)
long <- long[!duplicated(paste(long$Equity_or_ratio, long$Ratio, long$Scenario, long$Target_quarter)), ]
write.csv(long, file.path(OUTD, "equity_counterfactual.csv"), row.names = FALSE)

# Summary: cumulative NIR forecast vs actual and vs frozen, per scenario
sumr <- do.call(rbind, lapply(split(long, paste(long$Equity_or_ratio, long$Ratio, long$Scenario, sep = " || ")), function(z) {
  data.frame(Equity_or_ratio = z$Equity_or_ratio[1], Ratio = z$Ratio[1], Scenario = z$Scenario[1],
             Real_time_usable = z$Real_time_usable[1],
             Cum_forecast_bn = sum(z$Forecast_bn), Cum_actual_bn = sum(z$Actual_bn), Cum_error_bn = sum(z$Error_bn),
             Quarterly_MAE_bn = mean(abs(z$Error_bn)))
}))
rownames(sumr) <- NULL
write.csv(sumr, file.path(OUTD, "equity_counterfactual_summary.csv"), row.names = FALSE)

# Fitted equations
coef_out <- do.call(rbind, lapply(list(NASDAQ_NIR = blk_nd, DJ_NIR = blk_dj, NASDAQ_C888 = blk_c888), function(b) {
  data.frame(Equation = b$label, Term = c("Intercept", "Own lag y(t-1)", "dlog equity (t)"),
             Estimate = b$fit$beta, SE = b$fit$se, t_value = b$fit$beta / b$fit$se, R2 = b$fit$r2, N = b$fit$n,
             Residual_sd_pp = b$fit$s, Training_mean_ratio_pct = b$ratio_bar)
}))
rownames(coef_out) <- NULL
write.csv(coef_out, file.path(OUTD, "derived/equity_counterfactual_fits.csv"), row.names = FALSE)
cat(sprintf("assets trend growth (training window, per quarter): %.4f%% (log units x100)\n", 100 * g_trend))
print(coef_out, digits = 4, row.names = FALSE)
print(sumr[, c("Equity_or_ratio", "Ratio", "Scenario", "Cum_forecast_bn", "Cum_actual_bn", "Cum_error_bn")], digits = 5, row.names = FALSE)
cat("Assets 2024Q2 (bn):", A_2024Q2, "\n")

# Library for the pre-registered lagged Hamilton-gap reconstruction (see PREREGISTRATION.md).
# Sources the frozen follow-up code read-only. Writes nothing by itself.

proj_dir <- "/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project"
setwd(proj_dir)
source("research_training_20261122/followup/origin_model.R")        # precompute, q, date, bank, assets, equity, short, gdp, spf
source("research_training_20261122/followup/alfred_control_inputs.R") # quarterly_controls(o), vintages
out_dir <- file.path(proj_dir, "research_regimes_20261126/hamilton_gap")

# Quarter labels on a fixed grid (1985 Q1 - 2027 Q4), so gap series can be indexed by position.
all_labels <- paste(rep(1985:2027, each = 4L), paste0("Q", 1:4))

# Lines from the Y-9C line file (USD thousands -> bn), aligned to q.
ms <- read.csv(file.path(proj_dir, "research_drivers_20261126/haiku_episode_angle/data_public/ms_lines_quarterly_2009Q1_2024Q2.csv"))
ms$Quarter <- quarter(ms$date)
stopifnot(identical(ms$Quarter, q))
A220 <- ms$nir_trading / 1e6            # Y-9C A220: trading
C888 <- ms$nir_investment_banking / 1e6 # Y-9C C888: investment banking, advisory, mgmt fees (5(d)(2))
C886 <- ms$nir_brokerage / 1e6          # Y-9C C886: brokerage and MF sales (5(d)(1))
TA <- assets                             # quarter-end total assets, bn (from origin_model.R)
NIR <- bank$NIR                          # total NIR, bn
lines_bn <- list(T2_NIR_TA = NIR, T3_A220_TA = A220, T4_C888_TA = C888, T5_C886_TA = C886)

# Specifications (fixed set).
specs <- list(
  S0 = list(id = "S0", name = "no_gap", type = "none"),
  S1 = list(id = "S1", name = "lag1", type = "lag", k = 1L),
  S2 = list(id = "S2", name = "lag2", type = "lag", k = 2L),
  S3 = list(id = "S3", name = "lag3", type = "lag", k = 3L),
  S4 = list(id = "S4", name = "lag4", type = "lag", k = 4L),
  S5 = list(id = "S5", name = "DL_lag1to4", type = "DL")
)
targets <- c("T1_NIR_USD", "T2_NIR_TA", "T3_A220_TA", "T4_C888_TA", "T5_C886_TA")

# Hamilton (2018) gap for one origin, using only that origin's vintage plus projected GDP after it.
# Block identical to gdp_driver()'s Hamilton branch: coefficients for quarter t use rows < t.
# Returns the gap by position in all_labels, with its source ("vintage" or "projected").
gap_series <- function(o) {
  vin <- gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")]
  stopifnot(nrow(vin) >= 120L, tail(vin$Quarter, 1L) == q[o - 1L])
  n <- nrow(vin)
  hm <- gdp_driver(vin$Real_GDP, j = 60:n, steps = horizon)$Hamilton
  G <- rep(NA_real_, length(all_labels))
  src <- rep(NA_character_, length(all_labels))
  pos_vin <- match(vin$Quarter, all_labels)
  G[pos_vin[60:n]] <- hm$Historical
  src[pos_vin] <- "vintage"
  pos_fut <- pos_vin[n] + seq_len(horizon)
  G[pos_fut] <- hm$Future
  src[pos_fut] <- "projected"
  list(G = G, source = src, origin = o, latest_vintage_quarter = vin$Quarter[n])
}

# Regressor for target positions `tp` under a specification.
# lag k: gap at target minus k. DL: mean of lags 1-4.
gap_regressor <- function(G, tp, spec) {
  if (spec$type == "lag") return(G[tp - spec$k])
  Reduce(`+`, lapply(1:4, function(j) G[tp - j])) / 4
}

# Frozen NIR-type equation (mirrors forecast_nir_from_gdp) with an optional gap regressor.
# y: target levels for origin rows 1..o; equity_hist: equity returns, same rows; ctrl: as-of controls.
forecast_target <- function(y, equity_hist, ctrl, gap_hist = NULL, gap_future = NULL,
                            future_equity = rep(0, horizon), window = 32L) {
  o <- length(y)
  rows <- tail(seq_len(o), window)
  dy <- diff1(y)
  x <- cbind(Intercept = 1, Equity = equity_hist[rows], Lag = lagged(dy, 1L)[rows],
             as.matrix(ctrl[rows - 1L, ]))
  pc <- as.matrix(as.data.frame(lapply(ctrl[seq_len(o - 1L), ], project, steps = horizon)))
  fx <- cbind(Intercept = 1, Equity = future_equity, pc)
  if (!is.null(gap_hist)) {
    x <- cbind(x, GAP = gap_hist)
    fx <- cbind(fx, GAP = gap_future)
  }
  valid <- complete.cases(x)
  stopifnot(sum(valid) >= window - 3L)
  beta <- lm.fit(x[valid, ], dy[rows][valid])$coefficients
  stopifnot(all(is.finite(beta)), abs(beta[["Lag"]]) < .95)
  force <- drop(fx %*% beta[colnames(fx)])
  last <- dy[o]
  inc <- vapply(force, function(f) {
    last <<- beta[["Lag"]] * last + f
    last
  }, 0.0)
  (y[o] + cumsum(inc) + mean(tail(y, 8L))) / 2
}

# Everything needed for one origin: frozen F, the project's GDP-gap NIR equations, and all
# candidate forecasts. target_dates: the 9 quarter-end dates after the origin.
run_origin <- function(o, target_dates) {
  ctrl <- quarterly_controls(o)
  stopifnot(nrow(ctrl) == o)
  rows <- tail(seq_len(o), 32L)
  gs <- gap_series(o)
  p_o <- match(q[o], all_labels)
  pos_hist <- match(q[rows], all_labels)
  pos_fut <- p_o + seq_len(horizon)

  frozen <- precompute(o, target_dates, origin_controls = ctrl)
  vin <- gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")]
  proj_rev <- forecast_nir_from_gdp(NIR[seq_len(o)], equity[seq_len(o)], ctrl, q[seq_len(o)], vin,
                                    window = 32L, future_equity_return = rep(0, horizon))

  nir_hat <- list()
  ratio_hat <- list()
  for (sid in names(specs)) {
    sp <- specs[[sid]]
    gh <- if (sp$type == "none") NULL else gap_regressor(gs$G, pos_hist, sp)
    gf <- if (sp$type == "none") NULL else gap_regressor(gs$G, pos_fut, sp)
    nir_hat[[sid]] <- forecast_target(NIR[seq_len(o)], equity[seq_len(o)], ctrl, gh, gf)
    for (tn in names(lines_bn)) {
      ratio_series <- 100 * lines_bn[[tn]][seq_len(o)] / TA[seq_len(o)]
      ratio_hat[[paste(sid, tn)]] <- forecast_target(ratio_series, equity[seq_len(o)], ctrl, gh, gf)
    }
  }

  list(origin = o, origin_quarter = q[o], gap = gs, frozen = frozen, proj_rev = proj_rev,
       nir_hat = nir_hat, ratio_hat = ratio_hat, ctrl = ctrl, p_o = p_o)
}

# PPNR for a candidate NIR path, using the frozen model's cost algebra:
# only the cost term depends on NIR, so PPNR_c = PPNR_F + (1 - .25*share) * (NIR_c - NIR_F).
ppnr_candidate <- function(frozen, nir_c) {
  f <- frozen$Forecast
  nir_f <- f$NIR
  ppnr_f <- f$II - f$IE + f$NIR - f$NIE
  ppnr_f + (1 - .25 * frozen$Compensation_share) * (nir_c - nir_f)
}

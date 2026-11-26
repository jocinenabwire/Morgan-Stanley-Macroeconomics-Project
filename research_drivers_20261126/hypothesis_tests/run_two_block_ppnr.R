# Two-block PPNR tests (training data only). Specification: PREREGISTRATION.md.
# Run from the repository root:
#   Rscript --vanilla research_drivers_20261126/hypothesis_tests/run_two_block_ppnr.R
# The follow-up helpers are only sourced (read-only). Outputs are written to hdir only.

hdir <- "research_drivers_20261126/hypothesis_tests"
ddir <- "research_drivers_20261126/haiku_episode_angle/data_public"
source("research_training_20261122/followup/origin_model.R")        # q, date, bank, assets, b, m, short, term, equity, controls, gdp, precompute, gdp_driver, lagged, diff1, quarter, forecast_nir_from_gdp, train
source("research_training_20261122/followup/alfred_control_inputs.R") # quarterly_controls(o)

H <- 9L
origins <- 34:53            # 20 origins: 2017 Q2 .. 2022 Q1
final_origin <- 62L         # 2024 Q2 (final training origin; IRF only, no outcomes used)
n <- length(q)
stopifnot(n == 62L, tail(q, 1L) == "2024 Q2", q[origins[1]] == "2017 Q2", q[max(origins)] == "2022 Q1")
later7 <- origins[origins >= which(q == "2020 Q3")]
stopifnot(length(later7) == 7L)

# ---------------------------------------------------------------- data
fred <- function(id) {
  z <- read.csv(file.path(ddir, paste0(id, ".csv")), stringsAsFactors = FALSE)
  names(z) <- c("date", "value")
  z$date <- as.Date(z$date)
  z$value <- suppressWarnings(as.numeric(z$value))
  stopifnot(max(z$date) <= as.Date("2024-06-30"))
  z
}
qagg <- function(z, fun) {
  v <- tapply(z$value, quarter(z$date), function(x) fun(x[is.finite(x)]))
  out <- as.numeric(v[q])
  stopifnot(length(out) == n, all(is.finite(out)))
  out
}
nas_avg <- qagg(fred("NASDAQCOM"), mean)
baa_avg <- qagg(fred("BAA10Y"), mean)
vix_max <- qagg(fred("VIXCLS"), max)

r3 <- as.numeric(short); slope <- as.numeric(term); r10 <- r3 + slope
stopifnot(all(is.finite(c(r3, slope))))
TA <- as.numeric(assets)
dep_bn <- as.numeric(b[["Interest-bearing domestic deposits"]]) / 1e6
ms <- read.csv(file.path(ddir, "ms_lines_quarterly_2009Q1_2024Q2.csv"), stringsAsFactors = FALSE)
stopifnot(nrow(ms) == n, max(abs(ms$total_assets / 1e6 - TA)) < 1e-9,
          max(abs(ms$dep_int_bearing_domestic / 1e6 - dep_bn)) < 1e-9)

II <- bank$II; IE <- bank$IE; NIR <- bank$NIR; NIE <- bank$NIE
NII <- II - IE; NNI <- NIR - NIE; PPNR <- NII + NNI
stopifnot(max(abs(train$PPNR / 1e6 - PPNR)) < 1e-9)

A <- c(TA[1L], (TA[-1L] + TA[-n]) / 2)      # A_1 := TA_1 (amendment, PREREGISTRATION.md section 7)
mr <- 400 * NII / A; nr <- 400 * NNI / A; qr <- 400 * NIR / A
dep <- 100 * dep_bn / TA
dif <- function(x) c(NA_real_, diff(x))
S <- list(dr3 = dif(r3), dr10 = dif(r10), dslope = dif(slope), dmr = dif(mr), ddep = dif(dep),
          dnas = 100 * dif(log(nas_avg)), dbaa = dif(baa_avg), vix = vix_max,
          nr = nr, qr = qr, dNII = dif(NII), dNIE = dif(NIE), dNIR = dif(NIR))

# ---------------------------------------------------------------- VAR(1) helpers
# Window for origin o: 32 transitions (o-31..o) plus one lag row (o-32).
win_rows <- function(o) (o - 32L):o
fit_var1 <- function(Y) {                   # Y: 33 x k ; y_t = C + B y_{t-1}
  X <- cbind(1, Y[-nrow(Y), , drop = FALSE])
  Z <- Y[-1L, , drop = FALSE]
  stopifnot(all(is.finite(X)), all(is.finite(Z)))
  co <- lm.fit(X, Z)$coefficients
  B <- t(co[-1L, , drop = FALSE])
  list(C = co[1L, ], B = B, k = ncol(Y), maxmod = max(Mod(eigen(B, only.values = TRUE)$values)))
}
forecast_var1 <- function(fit, y0, H = 9L) {
  out <- matrix(NA_real_, H, fit$k)
  y <- y0
  for (h in seq_len(H)) { y <- fit$C + drop(fit$B %*% y); out[h, ] <- y }
  out
}
irf_path <- function(fit, shock_idx, H = 9L) {   # (i) state perturbation of +1 at h = 1, then VAR dynamics
  delta <- matrix(0, H, fit$k)
  e <- numeric(fit$k); e[shock_idx] <- 1
  delta[1L, ] <- e
  for (h in 2:H) delta[h, ] <- drop(fit$B %*% delta[h - 1L, ])
  delta
}
irf_levelshift <- function(fit, shock_idx, H = 9L) {  # (ii) +1pp level shift of the rate path: rate forced to baseline after h = 1
  delta <- matrix(0, H, fit$k)
  e <- numeric(fit$k); e[shock_idx] <- 1
  delta[1L, ] <- e
  for (h in 2:H) { delta[h, ] <- drop(fit$B %*% delta[h - 1L, ]); delta[h, shock_idx] <- 0 }
  delta
}
ols_stats <- function(y, x) {
  X <- cbind(1, x)
  b <- solve(crossprod(X), crossprod(X, y))
  e <- y - X %*% b
  s2 <- sum(e^2) / (length(y) - 2L)
  V <- s2 * solve(crossprod(X))
  c(beta = unname(b[2L]), se = sqrt(V[2L, 2L]), t = unname(b[2L] / sqrt(V[2L, 2L])))
}

mods <- list(A = c("dr3", "dmr"), B = c("dr3", "ddep", "dmr"), C = c("dr3", "dslope", "dmr"),
             V10 = c("dr10", "dmr"), E = c("dnas", "dbaa", "nr"), F = c("dnas", "vix", "nr"),
             G = c("dnas", "qr"))
Ymat <- function(v, r) do.call(cbind, lapply(v, function(s) S[[s]][r]))

# ---------------------------------------------------------------- forecasts at the 20 origins
fc_rows <- list(); diag_rows <- list(); repro <- list(); bridge <- list()
add_fc <- function(target, model, o, fc_vec, act) {
  fc_rows[[length(fc_rows) + 1L]] <<- data.frame(target = target, model = model, origin = q[o],
    origin_index = o, lead = seq_len(H), forecast = as.numeric(fc_vec), actual = as.numeric(act),
    stringsAsFactors = FALSE)
}
for (o in origins) {
  r <- win_rows(o); tg <- o + seq_len(H); Ao <- A[o]
  fits <- list(); fcs <- list(); mm <- c()
  for (nm in names(mods)) {
    Y <- Ymat(mods[[nm]], r)
    fits[[nm]] <- fit_var1(Y)
    fcs[[nm]] <- forecast_var1(fits[[nm]], Y[nrow(Y), ], H)
    mm[nm] <- fits[[nm]]$maxmod
  }
  diag_rows[[length(diag_rows) + 1L]] <- data.frame(origin = q[o], model = names(mm),
    max_modulus = unname(mm), unstable = unname(mm) >= 1, fit_failed = FALSE, stringsAsFactors = FALSE)

  # NII block (margin VARs are on annualised ratios; dollars via frozen origin average assets)
  nii_A   <- (mr[o] + cumsum(fcs$A[, 2L]))   * Ao / 400
  nii_B   <- (mr[o] + cumsum(fcs$B[, 3L]))   * Ao / 400
  nii_C   <- (mr[o] + cumsum(fcs$C[, 3L]))   * Ao / 400
  nii_V10 <- (mr[o] + cumsum(fcs$V10[, 2L])) * Ao / 400
  nii_D   <- (nii_A + nii_C + nii_V10) / 3
  pc <- precompute(o, date[tg], origin_controls = quarterly_controls(o))$Forecast   # frozen candidate
  repro[[length(repro) + 1L]] <- data.frame(origin_index = o, origin = q[o], lead = seq_len(H),
    fr_II = pc$II, fr_IE = pc$IE, fr_NIR = pc$NIR, fr_NIE = pc$NIE, stringsAsFactors = FALSE)
  nii_damp <- pc$II - pc$IE
  nii_rep  <- rep(NII[o], H)
  # NNI block
  nni_E <- fcs$E[, 3L] * Ao / 400
  nni_F <- fcs$F[, 3L] * Ao / 400
  nir_G <- fcs$G[, 2L] * Ao / 400
  ab <- lm.fit(cbind(1, S$dNIR[r[-1L]]), S$dNIE[r[-1L]])$coefficients
  nie_G <- numeric(H); pn <- NIE[o]; pr <- NIR[o]
  for (h in seq_len(H)) {
    nie_G[h] <- pn + ab[1L] + ab[2L] * (nir_G[h] - pr)
    pn <- nie_G[h]; pr <- nir_G[h]
  }
  nni_G <- nir_G - nie_G
  bridge[[length(bridge) + 1L]] <- data.frame(origin = q[o], a = unname(ab[1L]), b = unname(ab[2L]), stringsAsFactors = FALSE)
  nni_rep <- rep(NNI[o], H)
  nni_tr4 <- rep(mean(nr[(o - 3L):o]) * Ao / 400, H)
  nni_dm8 <- rep((0.5 * nr[o] + 0.5 * mean(nr[(o - 7L):o])) * Ao / 400, H)
  ppnr_rep <- rep(PPNR[o], H)
  ppnr_frozen <- pc$II - pc$IE + pc$NIR - pc$NIE

  add_fc("NII", "NII_REP", o, nii_rep, NII[tg])
  add_fc("NII", "NII_DAMP", o, nii_damp, NII[tg])
  add_fc("NII", "NII_A", o, nii_A, NII[tg])
  add_fc("NII", "NII_B", o, nii_B, NII[tg])
  add_fc("NII", "NII_C", o, nii_C, NII[tg])
  add_fc("NII", "NII_D", o, nii_D, NII[tg])
  add_fc("NII", "NII_V10", o, nii_V10, NII[tg])
  add_fc("NNI", "NNI_REP", o, nni_rep, NNI[tg])
  add_fc("NNI", "NNI_TR4", o, nni_tr4, NNI[tg])
  add_fc("NNI", "NNI_DM8", o, nni_dm8, NNI[tg])
  add_fc("NNI", "NNI_E", o, nni_E, NNI[tg])
  add_fc("NNI", "NNI_F", o, nni_F, NNI[tg])
  add_fc("NNI", "NNI_G", o, nni_G, NNI[tg])
  # descriptive only (not pre-registered): the NNI implied by the frozen four-component candidate, NIR - NIE
  add_fc("NNI", "NNI_FROZEN_IMPLIED", o, pc$NIR - pc$NIE, NNI[tg])
  add_fc("PPNR", "PPNR_REP", o, ppnr_rep, PPNR[tg])
  add_fc("PPNR", "PPNR_FROZEN", o, ppnr_frozen, PPNR[tg])
  nii_set <- list(NII_DAMP = nii_damp, NII_A = nii_A, NII_B = nii_B, NII_C = nii_C, NII_D = nii_D)
  nni_set <- list(NNI_REP = nni_rep, NNI_TR4 = nni_tr4, NNI_DM8 = nni_dm8, NNI_E = nni_E, NNI_F = nni_F, NNI_G = nni_G)
  for (a in names(nii_set)) for (g in names(nni_set)) {
    add_fc("PPNR", paste0("PPNR:", a, "+", g), o, nii_set[[a]] + nni_set[[g]], PPNR[tg])
  }
  cat("origin", q[o], "max modulus:", paste(names(mm), round(mm, 3), collapse = " "), "\n")
}

fc <- do.call(rbind, fc_rows)
fc$err <- fc$forecast - fc$actual
fc$ae <- abs(fc$err)
fc$sq <- fc$err^2
fc$ape <- 100 * fc$ae / abs(fc$actual)
stopifnot(all(is.finite(fc$forecast)), all(is.finite(fc$actual)), nrow(fc) == 20L * H * length(unique(fc$model)))
fc$late7 <- fc$origin_index %in% later7
diag_df <- do.call(rbind, diag_rows)
repro_df <- do.call(rbind, repro)
bridge_df <- do.call(rbind, bridge)

# ---------------------------------------------------------------- reproduction of the frozen candidate and damped margin
saved <- read.csv("research_training_20261122/followup/alfred_control_forecasts.csv", stringsAsFactors = FALSE)
sv <- saved[saved$Model == "As-of credit and labor", ]
rp <- merge(sv, data.frame(Origin = repro_df$origin, Lead = repro_df$lead,
                           fr_NIR = repro_df$fr_NIR,
                           fr_PPNR = repro_df$fr_II - repro_df$fr_IE + repro_df$fr_NIR - repro_df$fr_NIE),
            by = c("Origin", "Lead"))
stopifnot(nrow(rp) == 180L)
frozen_mape <- mean(abs(rp$fr_PPNR / rp$PPNR_actual - 1)) * 100
saved_scores <- read.csv("research_training_20261122/followup/alfred_control_scores.csv", stringsAsFactors = FALSE)
saved_mape <- saved_scores$PPNR_MAPE[saved_scores$Scope == "All 20" & saved_scores$Model == "As-of credit and labor"]
ref_nii <- read.csv("research_training_20261122/followup/net_interest_forecasts.csv", stringsAsFactors = FALSE)
damp_vs <- do.call(rbind, lapply(split(ref_nii, ref_nii$Model), function(d) {
  x <- merge(d, repro_df, by.x = c("Origin", "Lead"), by.y = c("origin", "lead"))
  data.frame(saved_model = d$Model[1L], n = nrow(x),
             max_abs_diff_NII = max(abs(x$Forecast_NII - (x$fr_II - x$fr_IE))), stringsAsFactors = FALSE)
}))
damp_vs <- damp_vs[order(damp_vs$max_abs_diff_NII), ]
repro_checks <- data.frame(check = c("frozen candidate PPNR MAPE, recomputed (all 20 origins, %)",
                                     "frozen candidate PPNR MAPE, saved in alfred_control_scores.csv (%)",
                                     "max abs diff recomputed vs saved PPNR, 180 cells (USD bn)",
                                     "max abs diff recomputed vs saved NIR, 180 cells (USD bn)"),
  value = c(frozen_mape, saved_mape, max(abs(rp$fr_PPNR - rp$PPNR)), max(abs(rp$fr_NIR - rp$NIR))),
  stringsAsFactors = FALSE)

# ---------------------------------------------------------------- scoring
scope_mask <- function(d, s) switch(s,
  "all20_h1-9" = rep(TRUE, nrow(d)), "all20_h1-4" = d$lead <= 4, "all20_h5-9" = d$lead >= 5,
  "late7_h1-9" = d$late7, "all20_Q7-9" = d$lead >= 7, "late7_Q7-9" = d$late7 & d$lead >= 7)
scope_names <- c("all20_h1-9", "all20_h1-4", "all20_h5-9", "late7_h1-9", "all20_Q7-9", "late7_Q7-9")
pooled_list <- list()
for (tt in unique(fc$target)) for (m in unique(fc$model[fc$target == tt])) {
  d0 <- fc[fc$target == tt & fc$model == m, ]
  for (s in scope_names) {
    d <- d0[scope_mask(d0, s), ]
    pooled_list[[length(pooled_list) + 1L]] <- data.frame(target = tt, model = m, scope = s,
      cells = nrow(d), origins = length(unique(d$origin_index)),
      MAE = mean(d$ae), RMSE = sqrt(mean(d$sq)), bias = mean(d$err),
      MAPE_pct = if (tt == "PPNR") mean(d$ape) else NA_real_, stringsAsFactors = FALSE)
  }
}
pooled <- do.call(rbind, pooled_list)

agg_mean <- function(by) {
  z <- aggregate(fc[c("ae", "err", "sq", "ape")], by = fc[by], FUN = mean)
  z$RMSE <- sqrt(z$sq); z$MAPE_pct <- ifelse(z$target == "PPNR", z$ape, NA_real_)
  names(z)[names(z) == "ae"] <- "MAE"; names(z)[names(z) == "err"] <- "bias"
  z$sq <- NULL; z$ape <- NULL
  z
}
by_h <- agg_mean(c("target", "model", "lead"))
by_o <- agg_mean(c("target", "model", "origin_index", "origin"))
names(by_o)[names(by_o) == "MAE"] <- "MAE_9leads"; names(by_o)[names(by_o) == "bias"] <- "bias_9leads"

benches <- list(NII = c("NII_REP", "NII_DAMP"), NNI = c("NNI_REP", "NNI_TR4", "NNI_DM8"),
                PPNR = c("PPNR_REP", "PPNR_FROZEN", "PPNR:NII_DAMP+NNI_REP"))
oMAE <- aggregate(ae ~ target + model + origin_index, data = fc, FUN = mean)
pair_list <- list()
for (tt in names(benches)) {
  mdl <- setdiff(unique(oMAE$model[oMAE$target == tt]), benches[[tt]])
  for (m in mdl) for (bm in benches[[tt]]) {
    a <- oMAE[oMAE$target == tt & oMAE$model == m, ]; b <- oMAE[oMAE$target == tt & oMAE$model == bm, ]
    a <- a[order(a$origin_index), ]; b <- b[order(b$origin_index), ]
    stopifnot(identical(a$origin_index, b$origin_index), nrow(a) == 20L)
    d <- a$ae - b$ae
    tstat <- mean(d) / (sd(d) / sqrt(length(d)))
    pair_list[[length(pair_list) + 1L]] <- data.frame(target = tt, model = m, benchmark = bm,
      pooled_MAE_model = mean(a$ae), pooled_MAE_bench = mean(b$ae), wins_of_20 = sum(d < 0),
      t_origin_paired = tstat, significant_5pct = abs(tstat) > 2.093, stringsAsFactors = FALSE)
  }
}
pairs <- do.call(rbind, pair_list)

# ---------------------------------------------------------------- IRFs, lit H04/H06/H14, ep H1
mr_idx <- 2L; rate_idx <- 1L            # A: (dr3, dmr); B: (dr3, ddep, dmr); C: (dr3, dslope, dmr)
mr_pos <- c(A = 2L, B = 3L, C = 3L)
irf_final <- list(); irf_cum4 <- list(); h4 <- list(); h6 <- list(); h1 <- list()
for (o in c(origins, final_origin)) {
  r <- win_rows(o); Ao <- A[o]
  fits <- list(A = fit_var1(Ymat(mods$A, r)), B = fit_var1(Ymat(mods$B, r)), C = fit_var1(Ymat(mods$C, r)))
  for (m in c("A", "B", "C")) {
    # (i) pre-registered: one-off +1pp in the rate change; the VAR propagates it (rate level drifts)
    dl <- irf_path(fits[[m]], 1L)
    flow <- cumsum(dl[, mr_pos[[m]]]) * Ao / 400                      # NII flow response (USD bn)
    # (ii) POST-HOC variant, added after (i) showed the rate level drifting to +2.8pp by quarter 4:
    #      a true +100bp level shift of the rate path (rate change +1 at h=1, rate forced to baseline after)
    dl2 <- irf_levelshift(fits[[m]], 1L)
    flow2 <- cumsum(dl2[, mr_pos[[m]]]) * Ao / 400
    if (o == final_origin) {
      irf_final[[length(irf_final) + 1L]] <- data.frame(origin = q[o], model = m, lead = seq_len(H),
        rate_level_state_pp = cumsum(dl[, 1L]), NII_flow_state_usd_bn = flow, NII_cum_state_usd_bn = cumsum(flow),
        rate_level_levelshift_pp = cumsum(dl2[, 1L]), NII_flow_levelshift_usd_bn = flow2,
        NII_cum_levelshift_usd_bn = cumsum(flow2), stringsAsFactors = FALSE)
    } else {
      irf_cum4[[length(irf_cum4) + 1L]] <- data.frame(origin = q[o], model = m,
        cum4_NII_state_usd_bn = sum(flow[1:4]), cum9_NII_state_usd_bn = sum(flow),
        cum4_NII_levelshift_usd_bn = sum(flow2[1:4]), cum9_NII_levelshift_usd_bn = sum(flow2),
        rate_level_h4_levelshift_pp = cumsum(dl2[, 1L])[4L], stringsAsFactors = FALSE)
    }
  }
  dC <- irf_path(fits$C, 2L)                                           # +1pp slope shock (lit H04)
  h4[[length(h4) + 1L]] <- data.frame(origin = q[o], margin_level_response_h4_pp = cumsum(dC[, 3L])[4L],
                                      stringsAsFactors = FALSE)
  h6[[length(h6) + 1L]] <- data.frame(origin = q[o], B_coef_dmr_on_lag_ddep = fits$B$B[3L, 2L],
                                      stringsAsFactors = FALSE)
  if (o != final_origin) {
    r1 <- (o - 31L):o                                                  # ep H1: same-quarter OLS on the window
    st <- ols_stats(S$dmr[r1], S$dr3[r1])
    h1[[length(h1) + 1L]] <- data.frame(origin = q[o], beta_lag0 = st[["beta"]], se = st[["se"]],
                                        t = st[["t"]], stringsAsFactors = FALSE)
  }
}
irf_final_df <- do.call(rbind, irf_final); irf_cum4_df <- do.call(rbind, irf_cum4)
h4_df <- do.call(rbind, h4); h6_df <- do.call(rbind, h6); h1_df <- do.call(rbind, h1)

# ---------------------------------------------------------------- ep H12: GDP coefficient in the project's NIR equation
gdp_rows <- list(); ref_checks <- list()
for (o in origins) {
  rows <- tail(seq_len(o), 32L)
  vint <- gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")]
  j <- match(q[rows - 1L], vint$Quarter)
  paths <- gdp_driver(vint$Real_GDP, j, NULL, H)
  paths[["2% gap change"]]$Historical[rows - 1L <= 4L] <- NA_real_
  dy <- diff1(bank$NIR[seq_len(o)])
  base <- cbind(Intercept = 1, Equity = equity[rows], Lag = lagged(dy, 1L)[rows], as.matrix(controls[rows - 1L, ]))
  for (drv in c("2% gap change", "Hamilton")) {
    g <- paths[[drv]]$Historical
    specs <- list(as_coded = cbind(base, GDP = g),
                  with_NASDAQ = cbind(base, NASDAQ = S$dnas[rows], GDP = g),
                  no_equity = cbind(Intercept = 1, Lag = lagged(dy, 1L)[rows], as.matrix(controls[rows - 1L, ]), GDP = g))
    for (sp in names(specs)) {
      x <- specs[[sp]]; y <- dy[rows]
      valid <- complete.cases(x) & is.finite(y)
      beta <- lm.fit(x[valid, , drop = FALSE], y[valid])$coefficients
      gdp_rows[[length(gdp_rows) + 1L]] <- data.frame(origin = q[o], driver = drv, spec = sp,
        n_obs = sum(valid), GDP_coef = unname(beta["GDP"]), stringsAsFactors = FALSE)
    }
  }
  # Reproduction: the project's own function returns GDP_weight per driver for the as-coded baseline.
  ref <- forecast_nir_from_gdp(bank$NIR[seq_len(o)], equity[seq_len(o)], controls[seq_len(o), ], q[seq_len(o)],
                               vint, window = 32L)
  asc <- do.call(rbind, gdp_rows[(length(gdp_rows) - 5L):length(gdp_rows)])
  asc <- asc[asc$spec == "as_coded", ]
  ref_checks[[length(ref_checks) + 1L]] <- data.frame(origin = q[o],
    project_GDP_weight_2pct = unname(ref$GDP_weight["2% gap change"]),
    replica_2pct = asc$GDP_coef[asc$driver == "2% gap change"],
    project_GDP_weight_Hamilton = unname(ref$GDP_weight["Hamilton"]),
    replica_Hamilton = asc$GDP_coef[asc$driver == "Hamilton"], stringsAsFactors = FALSE)
}
gdp_df <- do.call(rbind, gdp_rows)
gdp_ref_df <- do.call(rbind, ref_checks)
gdp_ref_df$max_abs_diff <- pmax(abs(gdp_ref_df$project_GDP_weight_2pct - gdp_ref_df$replica_2pct),
                                abs(gdp_ref_df$project_GDP_weight_Hamilton - gdp_ref_df$replica_Hamilton))

# ---------------------------------------------------------------- write outputs
wr <- function(x, f) write.csv(x, file.path(hdir, f), row.names = FALSE)
wr(pooled, "scores_pooled.csv")
wr(pairs, "scores_pairwise.csv")
wr(by_h, "scores_by_horizon.csv")
wr(by_o, "scores_by_origin.csv")
wr(fc[c("target", "model", "origin", "origin_index", "lead", "forecast", "actual", "err")], "forecasts_long.csv")
wr(diag_df, "var_diagnostics.csv")
wr(bridge_df, "nie_bridge_coefficients.csv")
wr(irf_final_df, "irf_final_origin_2024Q2.csv")
wr(irf_cum4_df, "irf_by_origin_cum4.csv")
wr(h4_df, "lit_H04_slope_response.csv")
wr(h6_df, "lit_H06_deposit_coef.csv")
wr(h1_df, "ep_H1_same_quarter_beta.csv")
wr(gdp_df, "ep_H12_gdp_coefficients.csv")
wr(gdp_ref_df, "reproduction_gdp_as_coded.csv")
wr(damp_vs, "reproduction_damped_margin_match.csv")
wr(repro_checks, "reproduction_checks.csv")
cat("\nFrozen candidate PPNR MAPE recomputed:", round(frozen_mape, 4), " saved:", round(saved_mape, 4), "\n")
cat("Damped-margin best matches:\n"); print(head(damp_vs, 3), row.names = FALSE)
cat("GDP as-coded replica max abs diff:", max(gdp_ref_df$max_abs_diff), "\n")
cat("Unstable VAR fits (max modulus >= 1):", sum(diag_df$unstable), "of", nrow(diag_df), "\n")
cat("Done.\n")

# Variant S: the frozen four-component PPNR candidate with its NII block replaced by ensemble D.
# Training data only (2009 Q1 to 2024 Q2). Pre-registration: research_drivers_20261126/nii_swap_test/PREREGISTRATION.md
# Run from the repository root:  Rscript --vanilla research_drivers_20261126/nii_swap_test/run_nii_swap.R
# Read-only inputs: the follow-up helpers are sourced; the prior test outputs and saved frozen files are read.
# Outputs go only to nii_swap_test/.

hdir <- "research_drivers_20261126/nii_swap_test"
pdir <- "research_drivers_20261126/hypothesis_tests"
fdir <- "research_training_20261122/followup"
ddir <- "research_drivers_20261126/haiku_episode_angle/data_public"

source(file.path(fdir, "origin_model.R"))          # frozen-candidate machinery (sourced only; writes nothing)
source(file.path(fdir, "alfred_control_inputs.R")) # quarterly_controls(o)

H <- 9L
origins <- 34:53            # 2017 Q2 ... 2022 Q1
final_origin <- 62L         # 2024 Q2
n <- length(q)
stopifnot(n == 62L, tail(q, 1L) == "2024 Q2", q[origins[1]] == "2017 Q2", q[max(origins)] == "2022 Q1")
later7 <- origins[origins >= which(q == "2020 Q3")]
stopifnot(length(later7) == 7L)

wr <- function(x, f) write.csv(x, file.path(hdir, f), row.names = FALSE)

# ---------------------------------------------------------------- series (same construction as the prior test)
r3 <- as.numeric(short); slope <- as.numeric(term); r10 <- r3 + slope
stopifnot(all(is.finite(c(r3, slope))))
TA <- as.numeric(assets)
ms <- read.csv(file.path(ddir, "ms_lines_quarterly_2009Q1_2024Q2.csv"), stringsAsFactors = FALSE)
stopifnot(nrow(ms) == n, max(abs(ms$total_assets / 1e6 - TA)) < 1e-9)
II <- bank$II; IE <- bank$IE; NIR <- bank$NIR; NIE <- bank$NIE
NII <- II - IE; NNI <- NIR - NIE; PPNR <- NII + NNI
stopifnot(max(abs(train$PPNR / 1e6 - PPNR)) < 1e-9)
A <- c(TA[1L], (TA[-1L] + TA[-n]) / 2)     # A_1 := TA_1 (prior test amendment, section 7)
mr <- 400 * NII / A
dif <- function(x) c(NA_real_, diff(x))
S <- list(dr3 = dif(r3), dr10 = dif(r10), dslope = dif(slope), dmr = dif(mr))

# ---------------------------------------------------------------- VAR(1) helpers (copied from the prior test's run_two_block_ppnr.R)
win_rows <- function(o) (o - 32L):o
fit_var1 <- function(Y) {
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
mods <- list(A = c("dr3", "dmr"), C = c("dr3", "dslope", "dmr"), V10 = c("dr10", "dmr"))
Ymat <- function(v, r) do.call(cbind, lapply(v, function(s) S[[s]][r]))

# NII path of one margin VAR, in dollars via the origin's average assets (prior test convention)
margin_path <- function(v, pos, o) {
  r <- win_rows(o); Y <- Ymat(v, r); fit <- fit_var1(Y)
  fc <- forecast_var1(fit, Y[nrow(Y), ], H)
  list(nii = (mr[o] + cumsum(fc[, pos])) * A[o] / 400, maxmod = fit$maxmod)
}
# ensemble D = equal-weight average in dollars of A, C, V10 (prior test, PREREGISTRATION section 2)
ens_D <- function(o) {
  a  <- margin_path(mods$A, 2L, o)
  cc <- margin_path(mods$C, 3L, o)
  v  <- margin_path(mods$V10, 2L, o)
  list(D = (a$nii + cc$nii + v$nii) / 3, A = a$nii, C = cc$nii, V10 = v$nii,
       maxmod = c(A = a$maxmod, C = cc$maxmod, V10 = v$maxmod))
}

# ---------------------------------------------------------------- Variant S at the 20 origins
wide <- list(); dg <- list()
for (o in origins) {
  tg <- o + seq_len(H)
  e <- ens_D(o)
  pc <- precompute(o, date[tg], origin_controls = quarterly_controls(o))$Forecast   # frozen candidate
  nii_fr <- pc$II - pc$IE
  delta <- e$D - nii_fr
  II_S <- pc$II + delta / 2
  IE_S <- pc$IE - delta / 2
  PPNR_S  <- (II_S - IE_S) + pc$NIR - pc$NIE
  PPNR_fr <- nii_fr + pc$NIR - pc$NIE
  wide[[length(wide) + 1L]] <- data.frame(origin_index = o, origin = q[o], lead = seq_len(H),
    target_quarter = q[tg], NII_act = NII[tg], PPNR_act = PPNR[tg],
    NII_rep = rep(NII[o], H), PPNR_rep = rep(PPNR[o], H),
    NII_fr = nii_fr, NII_D = e$D, delta = delta,
    II_fr = pc$II, IE_fr = pc$IE, NIR_fr = pc$NIR, NIE_fr = pc$NIE,
    II_S = II_S, IE_S = IE_S, NIR_S = pc$NIR, NIE_S = pc$NIE,
    NII_S = II_S - IE_S, PPNR_S = PPNR_S, PPNR_fr = PPNR_fr, stringsAsFactors = FALSE)
  dg[[length(dg) + 1L]] <- data.frame(origin = q[o], maxmod_A = unname(e$maxmod["A"]),
    maxmod_C = unname(e$maxmod["C"]), maxmod_V10 = unname(e$maxmod["V10"]), stringsAsFactors = FALSE)
  cat("origin", q[o], "done\n")
}
W <- do.call(rbind, wide)
dg <- do.call(rbind, dg)
stopifnot(nrow(W) == 180L)

# accounting identity checks
id_identity <- max(abs((W$II_S - W$IE_S + W$NIR_S - W$NIE_S) - W$PPNR_S))
id_shift    <- max(abs(W$PPNR_S - (W$PPNR_fr + W$delta)))
id_nii      <- max(abs(W$NII_S - W$NII_D))
stopifnot(id_identity < 1e-9, id_shift < 1e-9, id_nii < 1e-9)

# ---------------------------------------------------------------- long table and scoring
mk <- function(tgt, mdl, f, a) data.frame(target = tgt, model = mdl, origin_index = W$origin_index,
  origin = W$origin, lead = W$lead, forecast = f, actual = a, stringsAsFactors = FALSE)
L <- rbind(mk("PPNR", "PPNR_S", W$PPNR_S, W$PPNR_act),
           mk("PPNR", "PPNR_FROZEN", W$PPNR_fr, W$PPNR_act),
           mk("PPNR", "PPNR_REP", W$PPNR_rep, W$PPNR_act),
           mk("NII", "NII_S_D", W$NII_D, W$NII_act),
           mk("NII", "NII_DAMP", W$NII_fr, W$NII_act),
           mk("NII", "NII_REP", W$NII_rep, W$NII_act))
L$err <- L$forecast - L$actual
L$ae <- abs(L$err); L$sq <- L$err^2
L$ape <- 100 * L$ae / abs(L$actual)
L$late7 <- L$origin_index %in% later7
stopifnot(all(is.finite(L$forecast)), nrow(L) == 6L * 180L)

scope_mask <- function(d, s) switch(s,
  "all20_h1-9" = rep(TRUE, nrow(d)), "all20_h1-4" = d$lead <= 4, "all20_h5-9" = d$lead >= 5,
  "late7_h1-9" = d$late7, "all20_Q7-9" = d$lead >= 7, "late7_Q7-9" = d$late7 & d$lead >= 7)
scope_names <- c("all20_h1-9", "all20_h1-4", "all20_h5-9", "late7_h1-9", "all20_Q7-9", "late7_Q7-9")
pool_rows <- list()
for (tm in unique(paste(L$target, L$model, sep = "|"))) {
  d0 <- L[paste(L$target, L$model, sep = "|") == tm, ]
  for (s in scope_names) {
    d <- d0[scope_mask(d0, s), ]
    pool_rows[[length(pool_rows) + 1L]] <- data.frame(target = d0$target[1L], model = d0$model[1L], scope = s,
      cells = nrow(d), origins = length(unique(d$origin_index)),
      MAE = mean(d$ae), RMSE = sqrt(mean(d$sq)), bias = mean(d$err),
      MAPE_pct = if (d0$target[1L] == "PPNR") mean(d$ape) else NA_real_, stringsAsFactors = FALSE)
  }
}
pooled <- do.call(rbind, pool_rows)

og <- aggregate(L[c("ae", "err", "ape")], by = list(target = L$target, model = L$model, origin_index = L$origin_index), FUN = mean)
names(og)[names(og) == "ae"] <- "MAE_9leads"; names(og)[names(og) == "err"] <- "bias_9leads"; names(og)[names(og) == "ape"] <- "MAPE_9leads"
og$origin <- q[og$origin_index]
og <- og[order(og$target, og$model, og$origin_index), c("target", "model", "origin_index", "origin", "MAE_9leads", "bias_9leads", "MAPE_9leads")]

hz <- aggregate(L[c("ae", "err", "sq", "ape")], by = list(target = L$target, model = L$model, lead = L$lead), FUN = mean)
hz$RMSE <- sqrt(hz$sq); hz$MAE <- hz$ae; hz$bias <- hz$err; hz$MAPE_pct <- ifelse(hz$target == "PPNR", hz$ape, NA_real_)
hz <- hz[order(hz$target, hz$model, hz$lead), c("target", "model", "lead", "MAE", "RMSE", "bias", "MAPE_pct")]

pp <- function(tgt, mdl, bmk, met) {
  a <- og[og$target == tgt & og$model == mdl, ]; b <- og[og$target == tgt & og$model == bmk, ]
  a <- a[order(a$origin_index), ]; b <- b[order(b$origin_index), ]
  stopifnot(identical(a$origin_index, b$origin_index), nrow(a) == 20L)
  d <- a[[met]] - b[[met]]
  tt <- mean(d) / (sd(d) / sqrt(length(d)))
  data.frame(target = tgt, model = mdl, benchmark = bmk, metric = met,
    pooled_model = mean(a[[met]]), pooled_benchmark = mean(b[[met]]), mean_paired_diff = mean(d),
    wins_model_lower_of_20 = sum(d < 0), losses_of_20 = sum(d > 0), t_paired = tt,
    significant_5pct = abs(tt) > 2.093, stringsAsFactors = FALSE)
}
paired <- rbind(pp("PPNR", "PPNR_S", "PPNR_FROZEN", "MAE_9leads"), pp("PPNR", "PPNR_S", "PPNR_FROZEN", "MAPE_9leads"),
                pp("PPNR", "PPNR_S", "PPNR_REP", "MAE_9leads"), pp("PPNR", "PPNR_S", "PPNR_REP", "MAPE_9leads"),
                pp("PPNR", "PPNR_FROZEN", "PPNR_REP", "MAE_9leads"),
                pp("NII", "NII_S_D", "NII_DAMP", "MAE_9leads"), pp("NII", "NII_S_D", "NII_REP", "MAE_9leads"))

# ---------------------------------------------------------------- reproduction checks
chk <- list()
add_chk <- function(name, value, tol) chk[[length(chk) + 1L]] <<- data.frame(check = name, value = value,
  tolerance = tol, pass = !is.na(value) && value <= tol, stringsAsFactors = FALSE)

scores <- read.csv(file.path(fdir, "alfred_control_scores.csv"), stringsAsFactors = FALSE)
s_all  <- scores[scores$Scope == "All 20" & scores$Model == "As-of credit and labor", ]
s_late <- scores[startsWith(scores$Scope, "Late seven Q7") & scores$Model == "As-of credit and labor", ]
stopifnot(nrow(s_all) == 1L, nrow(s_late) == 1L)
saved_mape <- s_all$PPNR_MAPE; saved_mae <- s_all$PPNR_MAE
saved_late_q79 <- s_late$PPNR_MAPE
frozen_mape_rc <- pooled$MAPE_pct[pooled$model == "PPNR_FROZEN" & pooled$scope == "all20_h1-9"]
frozen_mae_rc  <- pooled$MAE[pooled$model == "PPNR_FROZEN" & pooled$scope == "all20_h1-9"]
add_chk("frozen PPNR MAPE all-20: recomputed minus saved (%)", abs(frozen_mape_rc - saved_mape), 1e-9)
add_chk("frozen PPNR MAE all-20: recomputed minus saved (bn)", abs(frozen_mae_rc - saved_mae), 1e-9)
late_rc <- pooled$MAPE_pct[pooled$model == "PPNR_FROZEN" & pooled$scope == "late7_Q7-9"]
add_chk("frozen PPNR MAPE later-seven Q7-9: recomputed minus saved (%)", abs(late_rc - saved_late_q79), 1e-9)

ac <- read.csv(file.path(fdir, "alfred_control_forecasts.csv"), stringsAsFactors = FALSE)
ac <- ac[ac$Model == "As-of credit and labor", ]
stopifnot(nrow(ac) == 180L)
m1 <- merge(ac, W, by.x = c("Origin", "Lead"), by.y = c("origin", "lead"))
stopifnot(nrow(m1) == 180L)
add_chk("frozen PPNR per cell: max |recomputed - saved| (bn)", max(abs(m1$PPNR - m1$PPNR_fr)), 1e-9)
add_chk("frozen NIR per cell: max |recomputed - saved| (bn)", max(abs(m1$NIR - m1$NIR_fr)), 1e-9)
add_chk("actual PPNR per cell: max |training - saved| (bn)", max(abs(m1$PPNR_actual - m1$PPNR_act)), 1e-9)

fl <- read.csv(file.path(pdir, "forecasts_long.csv"), stringsAsFactors = FALSE)
cmp_prior <- function(tgt, mdl, col) {
  x <- fl[fl$target == tgt & fl$model == mdl, c("origin_index", "lead", "forecast", "actual")]
  stopifnot(nrow(x) == 180L)
  m <- merge(x, W, by = c("origin_index", "lead"))
  stopifnot(nrow(m) == 180L)
  max(abs(m$forecast - m[[col]]))
}
add_chk("D NII forecasts vs prior test NII_D: max |diff| (bn)", cmp_prior("NII", "NII_D", "NII_D"), 1e-9)
add_chk("damped NII vs prior test NII_DAMP: max |diff| (bn)", cmp_prior("NII", "NII_DAMP", "NII_fr"), 1e-9)
add_chk("frozen PPNR vs prior test PPNR_FROZEN: max |diff| (bn)", cmp_prior("PPNR", "PPNR_FROZEN", "PPNR_fr"), 1e-9)
xa <- fl[fl$target == "NII" & fl$model == "NII_D", ]; xa <- merge(xa, W, by = c("origin_index", "lead"))
add_chk("actual NII vs prior test: max |diff| (bn)", max(abs(xa$actual - xa$NII_act)), 1e-9)

pr <- read.csv(file.path(pdir, "scores_pooled.csv"), stringsAsFactors = FALSE)
pr_d <- pr[pr$target == "NII" & pr$model == "NII_D" & pr$scope == "all20_h1-9", ]
add_chk("NII_D all-20 MAE vs prior scores_pooled.csv (bn)", abs(pooled$MAE[pooled$model == "NII_S_D" & pooled$scope == "all20_h1-9"] - pr_d$MAE), 1e-9)
pr_f <- pr[pr$target == "PPNR" & pr$model == "PPNR_FROZEN" & pr$scope == "all20_h1-9", ]
add_chk("frozen all-20 PPNR MAE vs prior scores_pooled.csv (bn)", abs(frozen_mae_rc - pr_f$MAE), 1e-9)

add_chk("identity: PPNR_S - (II_S - IE_S + NIR - NIE), max (bn)", id_identity, 1e-9)
add_chk("shift: PPNR_S - (PPNR_frozen + delta), max (bn)", id_shift, 1e-9)
add_chk("NII_S - NII_D, max (bn)", id_nii, 1e-9)

chk_df <- do.call(rbind, chk)
wr(chk_df, "reproduction_checks.csv")
cat("\nReproduction checks:\n"); print(chk_df, row.names = FALSE)
stopifnot(all(chk_df$pass))

# ---------------------------------------------------------------- decision rule (PREREGISTRATION section 4)
g <- function(mdl, scp, met) pooled[pooled$model == mdl & pooled$scope == scp, met]
rule <- data.frame(
  rule = c("1: all-20 PPNR MAE (bn) lower than frozen", "2: all-20 PPNR MAPE (%) lower than frozen",
           "3: later-seven Q7-9 PPNR MAPE (%) not higher than frozen"),
  variant_S = c(g("PPNR_S", "all20_h1-9", "MAE"), g("PPNR_S", "all20_h1-9", "MAPE_pct"), g("PPNR_S", "late7_Q7-9", "MAPE_pct")),
  frozen_saved = c(saved_mae, saved_mape, saved_late_q79),
  test = c("<", "<", "<="), stringsAsFactors = FALSE)
rule$pass <- c(rule$variant_S[1] < rule$frozen_saved[1], rule$variant_S[2] < rule$frozen_saved[2], rule$variant_S[3] <= rule$frozen_saved[3])
rule$pass_rounded <- c(rule$variant_S[1] < 0.690, rule$variant_S[2] < 19.16, rule$variant_S[3] <= 20.49)
replace_S <- all(rule$pass)
replace_S_rounded <- all(rule$pass_rounded)
wr(rule, "decision_rule_table.csv")
cat("\nDecision rule:\n"); print(rule, row.names = FALSE, digits = 6)
cat("Variant S replaces frozen (saved thresholds):", replace_S, "\n")
cat("Variant S replaces frozen (rounded thresholds, reported only):", replace_S_rounded, "\n")

wr(pooled, "scores_pooled.csv")
wr(og, "scores_by_origin.csv")
wr(hz, "scores_by_horizon.csv")
wr(paired, "scores_paired.csv")
wr(W, "variant_S_forecasts_wide.csv")

# ---------------------------------------------------------------- final-origin frozen forecast (step 3; written whichever way the decision goes)
fin <- ens_D(final_origin)
fz <- read.csv(file.path(fdir, "frozen_macro_vintage_forecasts_2024Q2.csv"), stringsAsFactors = FALSE)
fz <- fz[fz$Model == "GDP, credit and labor vintages", ]
exp_dates <- c("2024-09-30", "2024-12-31", "2025-03-31", "2025-06-30", "2025-09-30",
               "2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30")
stopifnot(nrow(fz) == 9L, identical(fz$Date, exp_dates))
II_f <- fz$II; IE_f <- fz$IE; NIR_f <- fz$NIR; NIE_f <- fz$NIE
nii_fr_f <- II_f - IE_f
delta_f <- fin$D - nii_fr_f
II_Sf <- II_f + delta_f / 2
IE_Sf <- IE_f - delta_f / 2
NII_Sf <- II_Sf - IE_Sf
PPNR_Sf <- NII_Sf + NIR_f - NIE_f
PPNR_frf <- nii_fr_f + NIR_f - NIE_f
fin_out <- data.frame(Model = "Variant S: GDP, credit and labor vintages + NII ensemble D",
  Date = fz$Date, II = II_Sf, IE = IE_Sf, NIR = NIR_f, NIE = NIE_f, NII = NII_Sf, PPNR = PPNR_Sf,
  stringsAsFactors = FALSE)
wr(fin_out, "frozen_variant_S_forecasts_2024Q2.csv")

tot_fz <- read.csv(file.path(fdir, "frozen_macro_vintage_totals.csv"), stringsAsFactors = FALSE)
tot_fz <- tot_fz[tot_fz$Model == "GDP, credit and labor vintages", ]
fin_chk <- data.frame(check = c("frozen 2024Q2 cumulative PPNR: recomputed minus archived totals (bn)",
                                "frozen 2024Q2 cumulative II: recomputed minus archived totals (bn)"),
                      value = c(abs(sum(PPNR_frf) - tot_fz$PPNR), abs(sum(II_f) - tot_fz$II)), stringsAsFactors = FALSE)
cat("\nFinal-origin checks:\n"); print(fin_chk, row.names = FALSE)
stopifnot(all(fin_chk$value < 1e-6))
tots <- data.frame(Model = c("GDP, credit and labor vintages (frozen, archived)", "Variant S (frozen + NII ensemble D)", "Change S minus frozen"),
  II = c(sum(II_f), sum(II_Sf), sum(II_Sf) - sum(II_f)), IE = c(sum(IE_f), sum(IE_Sf), sum(IE_Sf) - sum(IE_f)),
  NIR = c(sum(NIR_f), sum(NIR_f), 0), NIE = c(sum(NIE_f), sum(NIE_f), 0),
  NII = c(sum(nii_fr_f), sum(NII_Sf), sum(delta_f)), PPNR = c(sum(PPNR_frf), sum(PPNR_Sf), sum(PPNR_Sf) - sum(PPNR_frf)),
  stringsAsFactors = FALSE)
wr(tots, "frozen_variant_S_totals_2024Q2.csv")
cat("\nFinal-origin totals (bn):\n"); print(tots, row.names = FALSE, digits = 10)
cat("\nD vs damped NII, final origin (bn per quarter):\n")
print(data.frame(date = fz$Date, NII_D = fin$D, NII_frozen = nii_fr_f, delta = delta_f), row.names = FALSE, digits = 6)

# ---------------------------------------------------------------- step 4: empirical 80% and 90% bands (Checkpoint 21 method)
calibrate <- function(x, nominal) {
  n <- length(x)
  k <- ceiling((n + 1L) * nominal - 1e-10)
  if (n < 5L || k > n) return(NA_real_)
  sort(abs(x))[k]
}
band <- function(res, point, dates) {
  do.call(rbind, lapply(c(0.8, 0.9), function(nominal) {
    w_lead <- vapply(1:9, function(h) calibrate(res$residual[res$lead == h], nominal), 0)
    path <- tapply(res$residual, res$origin, sum)
    w_cum <- calibrate(as.numeric(path), nominal)
    pred <- c(point, sum(point))
    hw <- c(w_lead, w_cum)
    data.frame(Nominal = nominal, Horizon = c(1:9, 0L), Date = c(dates, tail(dates, 1L)),
      Type = c(rep("Quarterly", 9L), "Cumulative 9Q"), Point = pred, Lower = pred - hw, Upper = pred + hw,
      Calibration_paths = length(unique(res$origin)), stringsAsFactors = FALSE)
  }))
}
res_fr <- data.frame(origin = ac$Origin, lead = ac$Lead, residual = ac$PPNR_actual - ac$PPNR, stringsAsFactors = FALSE)
res_S  <- data.frame(origin = W$origin, lead = W$lead, residual = W$PPNR_act - W$PPNR_S, stringsAsFactors = FALSE)
frozen_point <- PPNR_frf
rng_fr <- band(res_fr, frozen_point, fz$Date)
ref <- read.csv(file.path(fdir, "frozen_forecast_empirical_ranges.csv"), stringsAsFactors = FALSE)
rm_ <- merge(rng_fr, ref, by = c("Nominal", "Horizon"))
stopifnot(nrow(rm_) == 20L)
rebuild_diff <- max(abs(c(rm_$Lower.x - rm_$Lower.y, rm_$Upper.x - rm_$Upper.y, rm_$Point.x - rm_$Point.y)))
wr(rng_fr[, c("Nominal", "Horizon", "Date", "Type", "Point", "Lower", "Upper")], "frozen_range_rebuilt_2024Q2.csv")
cat("\nFrozen range rebuild vs archived frozen_forecast_empirical_ranges.csv, max |diff| (bn):", rebuild_diff, "\n")
rng_S <- band(res_S, PPNR_Sf, fz$Date)
wr(rng_S[, c("Nominal", "Horizon", "Date", "Type", "Point", "Lower", "Upper", "Calibration_paths")], "variant_S_empirical_range_2024Q2.csv")
cat("\nVariant S empirical range at 2024 Q2 (bn):\n")
print(rng_S[rng_S$Horizon == 0L, c("Nominal", "Point", "Lower", "Upper")], row.names = FALSE, digits = 8)
cat("Frozen archived cumulative range (bn): 0.8 ->", ref$Lower[ref$Nominal == 0.8 & ref$Horizon == 0], "to", ref$Upper[ref$Nominal == 0.8 & ref$Horizon == 0], "\n")

# ---------------------------------------------------------------- summary to stdout
cat("\nPooled PPNR and NII (all-20 h1-9; later-seven Q7-9):\n")
print(pooled[pooled$scope %in% c("all20_h1-9", "late7_Q7-9"), c("target", "model", "scope", "cells", "MAE", "RMSE", "bias", "MAPE_pct")], row.names = FALSE, digits = 6)
cat("\nPaired (origin-level, all-20 h1-9):\n")
print(paired, row.names = FALSE, digits = 5)
cat("\nDone.\n")

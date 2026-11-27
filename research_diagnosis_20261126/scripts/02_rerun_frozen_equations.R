# POST-TEST DIAGNOSIS. The 2024Q3-2026Q3 outcomes are already spent; results are not clean out-of-sample evidence.
# Re-runs the frozen NIR and NIE equations from the 2024 Q2 origin, with coefficients estimated inside the
# origin window exactly as in research_training_20261122/followup/origin_model.R, gdp_revenue_model.R and
# net_interest_model.R. Only the future input paths are replaced by realized values.
# Net interest is held at the frozen model's own path (it does not depend on the NIR inputs, and NIE uses it only
# through n = II - IE). Run from the repository root:  Rscript --vanilla research_diagnosis_20261126/scripts/02_rerun_frozen_equations.R
suppressWarnings(source("research_training_20261122/followup/origin_model.R"))   # defines data, functions; no forecasts run
source(file.path(out, "alfred_control_inputs.R"))                                # quarterly_controls(), ALFRED-vintage controls
OUTD <- "research_diagnosis_20261126"
steps <- 9L
o <- 62L
known <- seq_len(o)
rows <- tail(seq_len(o), 32L)
target_dates <- seq(as.Date("2024-10-01"), by = "quarter", length.out = 9L) - 1L
target_q <- quarter(target_dates)
net <- bank$II - bank$IE                      # defined inside precompute() upstream; re-created here
origin_controls <- quarterly_controls(o)
vintage <- gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")]

# ---- frozen reference (unchanged precompute) and its NII path
ref <- precompute(o, target_dates, origin_controls = origin_controls)$Forecast
frz <- read.csv(file.path(out, "frozen_macro_vintage_forecasts_2024Q2.csv"))
frz <- subset(frz, Model == "GDP, credit and labor vintages")
n_path <- ref$II - ref$IE                     # = net interest forecast n used inside NIE

# ---- realized inputs
inp <- read.csv(file.path(OUTD, "derived/realized_inputs_2024Q2_2026Q3.csv"), stringsAsFactors = FALSE)
pick <- function(col, qs) { v <- inp[[col]][match(qs, inp$Quarter)]; stopifnot(!anyNA(v)); as.numeric(v) }
qs_lag <- c("2024 Q2", "2024 Q3", "2024 Q4", "2025 Q1", "2025 Q2", "2025 Q3", "2025 Q4", "2026 Q1", "2026 Q2")  # for controls: target quarter minus 1
qs_tgt <- c("2024 Q3", "2024 Q4", "2025 Q1", "2025 Q2", "2025 Q3", "2025 Q4", "2026 Q1", "2026 Q2", "2026 Q3")
qs_gdp <- c("2024 Q2", "2024 Q3", "2024 Q4", "2025 Q1", "2025 Q2", "2025 Q3", "2025 Q4", "2026 Q1", "2026 Q2", "2026 Q3")
REAL <- list(
  GDP      = pick("GDP_growth_100dlog", qs_gdp),
  Credit   = pick("NFCI_credit_qmean", qs_lag),
  Vacancies = pick("Log_vacancies_per_unemployed", qs_lag),
  Wages    = pick("Wage_growth_yoy", qs_lag),
  Equity   = pick("Equity_dlog100", qs_tgt),
  CPI      = pick("CPI_inflation_ann", qs_tgt)
)

# ---- one re-run of the frozen NIR and NIE equations.  Each argument NULL = frozen (projected) path.
rerun <- function(gdp_g = NULL, cred = NULL, vac = NULL, wag = NULL, eq = NULL, cpi = NULL, cre_chg = NULL) {
  # NIR: copy of forecast_nir_from_gdp() with the same GDP drivers and regressions
  j <- match(q[rows - 1L], vintage$Quarter)
  stopifnot(!anyNA(j))
  gp <- gdp_driver(vintage[[2L]], j, gdp_g, steps)
  dy <- diff1(bank$NIR[known])
  hist_x <- cbind(Intercept = 1, Equity = equity[rows], Lag = lagged(dy, 1L)[rows],
                  as.matrix(origin_controls[rows - 1L, ]))
  proj <- as.matrix(as.data.frame(lapply(origin_controls[seq_len(o - 1L), ], project, steps = steps)))
  if (!is.null(cred)) proj[, "Credit"] <- cred
  if (!is.null(vac)) proj[, "Vacancies"] <- vac
  if (!is.null(wag)) proj[, "Wages"] <- wag
  fut_eq <- if (is.null(eq)) rep(0, steps) else eq          # frozen model holds future equity return at zero
  fut_x <- cbind(Intercept = 1, Equity = fut_eq, proj)
  specs <- lapply(names(gp), function(nm) {
    x <- cbind(hist_x, GDP = gp[[nm]]$Historical)
    valid <- complete.cases(x)
    stopifnot(sum(valid) >= 29L)
    beta <- lm.fit(x[valid, ], dy[rows][valid])$coefficients
    stopifnot(all(is.finite(beta)), abs(beta[["Lag"]]) < .95)
    fx <- cbind(fut_x, GDP = gp[[nm]]$Future)
    force <- drop(fx %*% beta[colnames(fx)])
    last <- dy[o]
    inc <- vapply(force, function(f) { last <<- beta[["Lag"]] * last + f; last }, 0.0)
    list(beta = beta, fx = fx, force = force, inc = inc,
         level = (bank$NIR[o] + cumsum(inc) + mean(tail(bank$NIR[known], 8L))) / 2)
  })
  names(specs) <- names(gp)
  nir <- (specs[[1]]$level + specs[[2]]$level) / 2

  # NIE: copy of precompute()'s NIE block
  delta <- diff1(bank$NIE[known])
  xn <- cbind(1, lag1(delta)[rows], diff1(cre[known])[rows])
  bn <- lm.fit(xn, delta[rows])$coefficients
  stopifnot(abs(bn[2L]) < .95)
  cre_c <- if (is.null(cre_chg)) rep(0, steps) else cre_chg
  e <- tail(delta, 1L)
  compact <- bank$NIE[o] + cumsum(vapply(seq_len(steps), function(h) {
    e <<- bn[1L] + bn[2L] * e + bn[3L] * cre_c[h]; e }, 0.0))
  pct <- comp[known] / (bank$NIR[known] + net[known])
  share <- vapply(target_q, function(t) {
    recent <- tail(which(substr(q[known], 6L, 7L) == substr(t, 6L, 7L)), 4L)
    .7 * median(tail(pct, 12L)) + .3 * median(pct[recent]) }, 0.0)
  if (is.null(cpi)) {
    x <- tail(prices[known], 32L); center <- mean(x)
    old <- head(x, -1L) - center; recent_p <- tail(x, -1L) - center
    phi <- sum(old * recent_p) / max(sum(old^2), 1e-8)
    cpi_path <- pmax(0, pmin(8, center + min(.92, max(-.7, phi))^seq_len(steps) * (prices[o] - center))) / 100
  } else cpi_path <- cpi / 100
  other <- mean(tail((bank$NIE - comp)[known], 4L))
  infl <- cumprod((1 + cpi_path)^.25)
  cost <- share * (nir + n_path) + other * infl
  nie <- .75 * compact + .25 * cost
  list(NIR = nir, NIE = nie, NIR_2pct = specs[[1]]$level, NIR_Ham = specs[[2]]$level,
       specs = specs, bn = bn, share = share, infl = infl, cpi_path = cpi_path, compact = compact, cost = cost)
}

# ---- verification: frozen inputs must reproduce the frozen file (tolerance 1e-7)
chk <- rerun()
d_nir <- max(abs(chk$NIR - ref$NIR)); d_nie <- max(abs(chk$NIE - ref$NIE))
d_file_nir <- max(abs(ref$NIR - frz$NIR)); d_file_nie <- max(abs(ref$NIE - frz$NIE))
stopifnot(d_nir < 1e-7, d_nie < 1e-7, d_file_nir < 1e-7, d_file_nie < 1e-7)
actual <- read.csv("data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv", check.names = FALSE)
act <- data.frame(Date = as.Date(actual$Date), II = actual[["Total interest income"]] / 1e6,
                  IE = actual[["Total interest expense"]] / 1e6, NIR = actual[["Total noninterest income"]] / 1e6,
                  NIE = actual[["Total noninterest expense"]] / 1e6)
stopifnot(identical(as.character(act$Date), as.character(target_dates)))

# ---- all 2^6 combinations of realized groups
players <- names(REAL)
subsets <- expand.grid(rep(list(c(FALSE, TRUE)), length(players)))
names(subsets) <- players
res <- vector("list", nrow(subsets))
for (r in seq_len(nrow(subsets))) {
  args <- lapply(players, function(p) if (subsets[r, p]) REAL[[p]] else NULL)
  names(args) <- players
  out_r <- do.call(rerun, c(list(gdp_g = args$GDP, cred = args$Credit, vac = args$Vacancies,
                                 wag = args$Wages, eq = args$Equity, cpi = args$CPI)))
  res[[r]] <- out_r
}
saveRDS(list(subsets = subsets, res = res, REAL = REAL, act = act, ref = ref, chk = chk),
        file.path(OUTD, "derived/rerun_all_subsets.rds"))

cum <- function(x) sum(x)
nir_err <- sapply(res, function(z) cum(z$NIR - act$NIR))
nie_err <- sapply(res, function(z) cum(z$NIE - act$NIE))
nii_err <- cum((ref$II - ref$IE) - (act$II - act$IE))
ppnr_err <- nii_err + nir_err - nie_err
label_of <- function(r) { g <- players[as.logical(subsets[r, ])]; if (length(g) == 0) "none (frozen)" else paste(g, collapse = " + ") }
nsz <- rowSums(subsets)
# Shapley values over the six realized-input groups
shapley <- function(v) {
  n <- length(players); phi <- numeric(n); names(phi) <- players
  idx_of <- function(mask) { which(apply(subsets, 1, function(s) all(s == mask))) }
  for (i in seq_len(n)) {
    others <- setdiff(seq_len(n), i)
    for (sz in 0:(n - 1)) {
      combos <- if (sz == 0) list(integer(0)) else combn(others, sz, simplify = FALSE)
      for (cmb in combos) {
        m0 <- rep(FALSE, n); m0[cmb] <- TRUE
        m1 <- m0; m1[i] <- TRUE
        w <- factorial(sz) * factorial(n - sz - 1) / factorial(n)
        phi[i] <- phi[i] + w * (v[idx_of(m1)] - v[idx_of(m0)])
      }
    }
  }
  phi
}
phi_nir <- shapley(nir_err); phi_nie <- shapley(nie_err); phi_ppnr <- shapley(ppnr_err)
stopifnot(abs(sum(phi_nir) - (nir_err[nsz == length(players)] - nir_err[nsz == 0])) < 1e-9)

# ---- summary tables
frozen_row <- which(nsz == 0)
full_row <- which(nsz == length(players))
summ <- data.frame(
  Scenario = sapply(seq_len(nrow(subsets)), label_of),
  Realized_groups = nsz,
  Cum_NIR_forecast = sapply(res, function(z) cum(z$NIR)),
  Cum_NIR_actual = cum(act$NIR),
  NIR_error_fc_minus_act = nir_err,
  Cum_NIE_forecast = sapply(res, function(z) cum(z$NIE)),
  Cum_NIE_actual = cum(act$NIE),
  NIE_error_fc_minus_act = nie_err,
  PPNR_error_fc_minus_act = ppnr_err
)
write.csv(summ, file.path(OUTD, "derived/rerun_all_subsets_summary.csv"), row.names = FALSE)
one <- summ[nsz <= 1, ]
loo <- summ[nsz == length(players) - 1, ]
shap <- data.frame(Group = players,
                   Shapley_NIR_error_change = phi_nir, Shapley_NIR_share_of_total = phi_nir / (nir_err[full_row] - nir_err[frozen_row]),
                   Shapley_NIE_error_change = phi_nie, Shapley_NIE_share_of_total = phi_nie / (nie_err[full_row] - nie_err[frozen_row]),
                   Shapley_PPNR_error_change = phi_ppnr, Shapley_PPNR_share_of_total = phi_ppnr / (ppnr_err[full_row] - ppnr_err[frozen_row]),
                   OneAtATime_NIR_error_change = sapply(players, function(p) nir_err[which(nsz == 1 & subsets[[p]])] - nir_err[frozen_row]),
                   OneAtATime_NIE_error_change = sapply(players, function(p) nie_err[which(nsz == 1 & subsets[[p]])] - nie_err[frozen_row]),
                   LeaveOneOut_NIR_error_change = sapply(players, function(p) nir_err[full_row] - nir_err[which(nsz == 5 & !subsets[[p]])]))

# ---- quarterly paths for the frozen, full-realized and one-at-a-time runs
paths <- data.frame(Date = target_dates, Quarter = target_q, Actual_NIR = act$NIR, Frozen_NIR = res[[frozen_row]]$NIR,
                    Realized_all_NIR = res[[full_row]]$NIR, Actual_NIE = act$NIE, Frozen_NIE = res[[frozen_row]]$NIE,
                    Realized_all_NIE = res[[full_row]]$NIE)
for (p in players) {
  r1 <- which(nsz == 1 & subsets[[p]])
  paths[[paste0("Only_", p, "_NIR")]] <- res[[r1]]$NIR
  paths[[paste0("Only_", p, "_NIE")]] <- res[[r1]]$NIE
}
write.csv(paths, file.path(OUTD, "derived/rerun_quarterly_paths.csv"), row.names = FALSE)
write.csv(shap, file.path(OUTD, "derived/shapley_by_group.csv"), row.names = FALSE)

# ---- Q3: fitted GDP coefficients at the origin, and an exact linear decomposition of the NIR path
coef_names <- c("Intercept", "Equity", "Lag", "Credit", "Vacancies", "Wages", "GDP")
coef_tab <- do.call(rbind, lapply(names(chk$specs), function(nm) {
  b <- chk$specs[[nm]]$beta
  data.frame(Spec = nm, as.list(setNames(as.numeric(b[coef_names]), coef_names)))
}))
write.csv(coef_tab, file.path(OUTD, "derived/nir_fitted_coefficients_2024Q2_origin.csv"), row.names = FALSE)
print(coef_tab, digits = 4)

# NIR_h = origin_level + (mean8 - origin)/2 + (1/4) * sum over specs of cumsum(last increments)
# last increments = Momentum + sum_k term_k, term_k(i) = sum_{j<=i} L^(i-j) * b_k * x_jk
nir_decomp <- function(z) {
  dy_o <- diff1(bank$NIR[known])[o]
  anchor <- (mean(tail(bank$NIR[known], 8L)) - bank$NIR[o]) / 2
  per <- lapply(z$specs, function(sp) {
    L <- sp$beta[["Lag"]]
    comp_list <- list(Momentum = cumsum(L^seq_len(steps) * dy_o))
    for (k in coef_names) {
      if (!(k %in% colnames(sp$fx))) next
      term <- vapply(seq_len(steps), function(i) sum(L^(i - seq_len(i)) * sp$beta[[k]] * sp$fx[seq_len(i), k]), 0.0)
      comp_list[[k]] <- cumsum(term)
    }
    comp_list
  })
  keys <- unique(unlist(lapply(per, names)))
  # NIR averages the two specs and each spec is halved: (1/4) * sum over specs == 0.5 * mean over specs
  contrib <- 0.5 * sapply(keys, function(k) rowMeans(sapply(per, function(ps) if (k %in% names(ps)) ps[[k]] else rep(0, steps))))
  contrib <- cbind(Mean_reversion_anchor = rep(anchor, steps), contrib)
  total <- rowSums(contrib)
  list(contrib = contrib, total = total, level = bank$NIR[o] + total)
}
dec <- nir_decomp(chk)
stopifnot(max(abs(dec$level - chk$NIR)) < 1e-9)
# realized-GDP version of the same decomposition (GDP group only)
gdp_only <- res[[which(nsz == 1 & subsets[["GDP"]])]]
dec_gdp_real <- nir_decomp(gdp_only)
stopifnot(max(abs(dec_gdp_real$level - gdp_only$NIR)) < 1e-9)
decomp_tab <- data.frame(Quarter = target_q, Origin_NIR = bank$NIR[o], Frozen_NIR = chk$NIR,
                         dec$contrib, Total_change = dec$total, check = dec$level - chk$NIR,
                         GDPreal_NIR = gdp_only$NIR, GDPreal_minus_frozen = gdp_only$NIR - chk$NIR,
                         GDPreal_GDP_term = dec_gdp_real$contrib[, "GDP"])
write.csv(decomp_tab, file.path(OUTD, "derived/nir_path_decomposition_frozen_and_gdp_realized.csv"), row.names = FALSE)
# the GDP-only increment (realized minus projected) equals the change in the GDP term, including its lag propagation
stopifnot(max(abs((gdp_only$NIR - chk$NIR) - (dec_gdp_real$contrib[, "GDP"] - dec$contrib[, "GDP"]))) < 1e-9)

# ---- checks file
cat(sprintf("frozen rerun vs origin_model precompute: max |NIR diff| = %.3g, max |NIE diff| = %.3g\n", d_nir, d_nie),
    sprintf("precompute vs frozen file (GDP, credit and labor vintages): max |NIR diff| = %.3g, max |NIE diff| = %.3g\n", d_file_nir, d_file_nie),
    sprintf("Shapley efficiency check passed. Frozen cum NIR error = %.4f, all-realized cum NIR error = %.4f\n",
            nir_err[frozen_row], nir_err[full_row]),
    sprintf("Frozen cum NIE error = %.4f, all-realized cum NIE error = %.4f\n", nie_err[frozen_row], nie_err[full_row]),
    file = file.path(OUTD, "derived/rerun_checks.txt"))
cat(readLines(file.path(OUTD, "derived/rerun_checks.txt")), sep = "\n")
print(summ[, c("Scenario", "Realized_groups", "NIR_error_fc_minus_act", "NIE_error_fc_minus_act", "PPNR_error_fc_minus_act")], digits = 4, row.names = FALSE)
print(shap, digits = 4, row.names = FALSE)
print(decomp_tab[, c("Quarter", "Origin_NIR", "Frozen_NIR", "Total_change", "GDPreal_NIR")], digits = 4, row.names = FALSE)

# ---- robustness: realized CRE index change in the NIE compact term. Fed CRE is available to 2025Q4 only;
# 2026 quarters are set to zero change (the frozen assumption), so this is a partial check.
cre_lv <- as.numeric(inp$CRE_index_fed[match(c("2024 Q3", "2024 Q4", "2025 Q1", "2025 Q2", "2025 Q3", "2025 Q4"), inp$Quarter)])
stopifnot(!anyNA(cre_lv))
cre_chg_partial <- c(diff(c(cre[known][o], cre_lv)), rep(0, 3))
cre_run <- rerun(cre_chg = cre_chg_partial)
cat(sprintf("CRE robustness (partial, 2026 = 0): cum NIE change vs frozen = %.4f bn; cum NIR change = %.4f bn\n",
            sum(cre_run$NIE - chk$NIE), sum(cre_run$NIR - chk$NIR)),
    file = file.path(OUTD, "derived/cre_robustness.txt"))
cat(readLines(file.path(OUTD, "derived/cre_robustness.txt")), sep = "\n")

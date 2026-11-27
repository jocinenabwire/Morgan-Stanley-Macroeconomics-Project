# s4_score_decision.R -- Step 4 of SPEC_D_FINAL.md (section 11): score F, D, CF on the 180 training cells,
# apply the decision rule mechanically, and write the descriptive items. Training data only.
# Run from repository root.
od <- "research_regimes_20261126/model_2024Q2/d_fee_bridge"
stopifnot(dir.exists(od))
log_lines <- character()
say <- function(...) { l <- paste0(...); log_lines <<- c(log_lines, l); cat(l, "\n", sep = "") }
suppressWarnings(source("research_training_20261122/followup/origin_model.R"))  # for origin-observable regime series
P <- m[["Dow Jones Total Stock Market Index (Level)"]]   # as in k_test/run_k_test.R section 4
cells <- read.csv(file.path(od, "s3_D_CF_cells_180.csv"), stringsAsFactors = FALSE)
stopifnot(nrow(cells) == 180L, !anyDuplicated(cells[, c("Origin", "Target", "Lead")]))
F_REF_MAE <- 0.690385708155218; F_REF_MAPE <- 19.1557144742054

mae  <- function(f, a) mean(abs(f - a))
mape <- function(f, a) { stopifnot(all(abs(a) > 0)); 100 * mean(abs(f / a - 1)) }
bias <- function(f, a) mean(f - a)
stopifnot(min(abs(cells$PPNR_A)) > 0)

# ---- pooled 180-cell scores ----------------------------------------------------------------------
sc <- function(pred, a) c(MAE = mae(pred, a), MAPE = mape(pred, a), bias = bias(pred, a))
F_s  <- sc(cells$PPNR_F,  cells$PPNR_A)
D_s  <- sc(cells$PPNR_D,  cells$PPNR_A)
CF_s <- sc(cells$PPNR_CF, cells$PPNR_A)
say(sprintf("S4 F pooled PPNR: MAE %.15f  MAPE %.13f  bias %.6f", F_s[1], F_s[2], F_s[3]))
say(sprintf("S4 D pooled PPNR: MAE %.15f  MAPE %.13f  bias %.6f", D_s[1], D_s[2], D_s[3]))
say(sprintf("S4 CF pooled PPNR: MAE %.15f  MAPE %.13f  bias %.6f", CF_s[1], CF_s[2], CF_s[3]))
stopifnot(abs(F_s[1] - F_REF_MAE) < 1e-9, abs(F_s[2] - F_REF_MAPE) < 1e-9)

# ---- SECTION 11 DECISION RULE (mechanical) -------------------------------------------------------
r1 <- D_s[1] < F_REF_MAE
r2 <- D_s[2] < F_REF_MAPE
years <- sort(unique(cells$Target_year))
loyo <- do.call(rbind, lapply(c(years, "none"), function(y) {
  d <- if (y == "none") cells else cells[cells$Target_year != y, ]
  data.frame(Omitted_target_year = y, Cells = nrow(d),
             F_MAE = mae(d$PPNR_F, d$PPNR_A), D_MAE = mae(d$PPNR_D, d$PPNR_A),
             Diff_D_minus_F_MAE = mae(d$PPNR_D, d$PPNR_A) - mae(d$PPNR_F, d$PPNR_A),
             stringsAsFactors = FALSE)
}))
r3 <- all(loyo$Diff_D_minus_F_MAE[loyo$Omitted_target_year != "none"] < 0)
r4 <- D_s[1] < CF_s[1] && D_s[2] < CF_s[2]
selected <- if (r1 && r2 && r3 && r4) "D" else "F"
write.csv(loyo, file.path(od, "s4_leave_one_target_year_out.csv"), row.names = FALSE)
say(sprintf("RULE 1) pooled PPNR MAE_D < %.15f: %s  (D %.15f)", F_REF_MAE, r1, D_s[1]))
say(sprintf("RULE 2) pooled PPNR MAPE_D < %.13f: %s  (D %.13f)", F_REF_MAPE, r2, D_s[2]))
say(sprintf("RULE 3) MAE_D - MAE_F strictly negative with each target year omitted (2017..2024): %s", r3))
for (i in seq_len(nrow(loyo))) say(sprintf("    omit %-5s cells=%3d  MAE_F=%.9f MAE_D=%.9f diff=%+.9f",
  loyo$Omitted_target_year[i], loyo$Cells[i], loyo$F_MAE[i], loyo$D_MAE[i], loyo$Diff_D_minus_F_MAE[i]))
say(sprintf("RULE 4) pooled PPNR MAE_D < MAE_CF (%.9f < %.9f): %s; MAPE_D < MAPE_CF (%.9f < %.9f): %s",
            D_s[1], CF_s[1], D_s[1] < CF_s[1], D_s[2], CF_s[2], D_s[2] < CF_s[2]))
say(sprintf("SELECTED by rule (section 11): %s", selected))

# ---- DESCRIPTIVE ITEMS (cannot change the decision) ----------------------------------------------
pooled_tab <- data.frame(Model = c("F", "D", "CF", "D minus F", "CF minus F", "D minus CF"),
  PPNR_MAE = c(F_s[1], D_s[1], CF_s[1], D_s[1] - F_s[1], CF_s[1] - F_s[1], D_s[1] - CF_s[1]),
  PPNR_MAPE = c(F_s[2], D_s[2], CF_s[2], D_s[2] - F_s[2], CF_s[2] - F_s[2], D_s[2] - CF_s[2]),
  PPNR_bias = c(F_s[3], D_s[3], CF_s[3], D_s[3] - F_s[3], CF_s[3] - F_s[3], D_s[3] - CF_s[3]),
  stringsAsFactors = FALSE)
write.csv(pooled_tab, file.path(od, "s4_pooled_scores.csv"), row.names = FALSE)
print(pooled_tab, digits = 10, row.names = FALSE)

# subsets: primary (15 origins) and fallback (5 origins)
sub_tab <- do.call(rbind, lapply(c("primary", "fallback"), function(b) {
  d <- cells[cells$Branch == b, ]
  data.frame(Subset = b, Origins = length(unique(d$Origin)), Cells = nrow(d),
    F_PPNR_MAE = mae(d$PPNR_F, d$PPNR_A), D_PPNR_MAE = mae(d$PPNR_D, d$PPNR_A), CF_PPNR_MAE = mae(d$PPNR_CF, d$PPNR_A),
    D_minus_CF_PPNR_MAE = mae(d$PPNR_D, d$PPNR_A) - mae(d$PPNR_CF, d$PPNR_A),
    D_minus_CF_PPNR_MAPE = mape(d$PPNR_D, d$PPNR_A) - mape(d$PPNR_CF, d$PPNR_A),
    D_minus_CF_C888_MAE = mae(d$C888_D, d$C888_A) - mae(d$C888_CF, d$C888_A),
    D_minus_F_PPNR_MAE = mae(d$PPNR_D, d$PPNR_A) - mae(d$PPNR_F, d$PPNR_A),
    CF_minus_F_PPNR_MAE = mae(d$PPNR_CF, d$PPNR_A) - mae(d$PPNR_F, d$PPNR_A),
    max_abs_D_minus_CF_PPNR = max(abs(d$PPNR_D - d$PPNR_CF)), stringsAsFactors = FALSE)
}))
write.csv(sub_tab, file.path(od, "s4_subsets_primary_fallback.csv"), row.names = FALSE)
print(sub_tab, digits = 8, row.names = FALSE)

# C888 component vs actual (pooled and by subset)
c888_tab <- data.frame(Model = c("D", "CF"),
  C888_MAE = c(mae(cells$C888_D, cells$C888_A), mae(cells$C888_CF, cells$C888_A)),
  C888_bias = c(bias(cells$C888_D, cells$C888_A), bias(cells$C888_CF, cells$C888_A)), stringsAsFactors = FALSE)
say(sprintf("S4 C888 pooled vs actual: D MAE %.6f bias %+.6f ; CF MAE %.6f bias %+.6f (bn)",
            c888_tab$C888_MAE[1], c888_tab$C888_bias[1], c888_tab$C888_MAE[2], c888_tab$C888_bias[2]))

# origin-level wins (origin PPNR MAE and MAPE, each out of 20)
by_origin <- do.call(rbind, lapply(split(cells, factor(cells$Origin, levels = unique(cells$Origin))), function(d) {
  data.frame(Origin = d$Origin[1], Branch = d$Branch[1],
    F_MAE = mae(d$PPNR_F, d$PPNR_A), D_MAE = mae(d$PPNR_D, d$PPNR_A), CF_MAE = mae(d$PPNR_CF, d$PPNR_A),
    F_MAPE = mape(d$PPNR_F, d$PPNR_A), D_MAPE = mape(d$PPNR_D, d$PPNR_A), CF_MAPE = mape(d$PPNR_CF, d$PPNR_A),
    D_C888_MAE = mae(d$C888_D, d$C888_A), CF_C888_MAE = mae(d$C888_CF, d$C888_A),
    cum9_NIE_err_F = sum(d$NIE_F - d$NIE_A), cum9_NIE_err_D = sum(d$NIE_D - d$NIE_A), cum9_NIE_err_CF = sum(d$NIE_CF - d$NIE_A),
    cum9_C888_err_D = sum(d$C888_D - d$C888_A), cum9_C888_err_CF = sum(d$C888_CF - d$C888_A),
    stringsAsFactors = FALSE)
}))
write.csv(by_origin, file.path(od, "s4_by_origin.csv"), row.names = FALSE)
say(sprintf("S4 origin wins on PPNR MAE, D below F: %d of 20; CF below F: %d of 20",
            sum(by_origin$D_MAE < by_origin$F_MAE), sum(by_origin$CF_MAE < by_origin$F_MAE)))
say(sprintf("S4 origin wins on PPNR MAPE, D below F: %d of 20; CF below F: %d of 20",
            sum(by_origin$D_MAPE < by_origin$F_MAPE), sum(by_origin$CF_MAPE < by_origin$F_MAPE)))
say(sprintf("S4 mean over 20 origins of |cum 9Q C888 error| (USD bn): D %.6f ; CF %.6f",
            mean(abs(by_origin$cum9_C888_err_D)), mean(abs(by_origin$cum9_C888_err_CF))))
say(sprintf("S4 mean over 20 origins of |cum 9Q NIE error| (USD bn): F %.6f ; D %.6f ; CF %.6f",
            mean(abs(by_origin$cum9_NIE_err_F)), mean(abs(by_origin$cum9_NIE_err_D)), mean(abs(by_origin$cum9_NIE_err_CF))))

# lead splits
groups <- c(as.list(1:9), list("1-4", "5-9"))
by_lead <- do.call(rbind, lapply(groups, function(g) {
  d <- if (is.character(g) && g == "1-4") cells[cells$Lead <= 4, ] else if (is.character(g) && g == "5-9") cells[cells$Lead >= 5, ] else cells[cells$Lead == g, ]
  data.frame(Group = if (is.character(g)) paste("Leads", g) else paste("Lead", g), Cells = nrow(d),
    F_MAE = mae(d$PPNR_F, d$PPNR_A), D_MAE = mae(d$PPNR_D, d$PPNR_A), CF_MAE = mae(d$PPNR_CF, d$PPNR_A),
    D_minus_F_MAE = mae(d$PPNR_D, d$PPNR_A) - mae(d$PPNR_F, d$PPNR_A),
    D_minus_CF_MAE = mae(d$PPNR_D, d$PPNR_A) - mae(d$PPNR_CF, d$PPNR_A),
    F_MAPE = mape(d$PPNR_F, d$PPNR_A), D_MAPE = mape(d$PPNR_D, d$PPNR_A), CF_MAPE = mape(d$PPNR_CF, d$PPNR_A),
    stringsAsFactors = FALSE)
}))
write.csv(by_lead, file.path(od, "s4_by_lead.csv"), row.names = FALSE)

# components: NIR, NIE, II, IE, NII (F, D, CF) and C888, REST against their actuals
comp_tab <- data.frame(Component = c("NIR (F)", "NIR (D)", "NIR (CF)", "NIE (F)", "NIE (D)", "NIE (CF)",
                                     "II (F)", "IE (F)", "NII (F)", "C888 (D)", "C888 (CF)", "REST (forecast, same D and CF)"),
  MAE = c(mae(cells$NIR_F, cells$NIR_A), mae(cells$NIR_D, cells$NIR_A), mae(cells$NIR_CF, cells$NIR_A),
          mae(cells$NIE_F, cells$NIE_A), mae(cells$NIE_D, cells$NIE_A), mae(cells$NIE_CF, cells$NIE_A),
          mae(cells$II_F, cells$II_A), mae(cells$IE_F, cells$IE_A), mae(cells$NII_F, cells$II_A - cells$IE_A),
          mae(cells$C888_D, cells$C888_A), mae(cells$C888_CF, cells$C888_A), mae(cells$REST_hat, cells$REST_A)),
  Bias = c(bias(cells$NIR_F, cells$NIR_A), bias(cells$NIR_D, cells$NIR_A), bias(cells$NIR_CF, cells$NIR_A),
           bias(cells$NIE_F, cells$NIE_A), bias(cells$NIE_D, cells$NIE_A), bias(cells$NIE_CF, cells$NIE_A),
           bias(cells$II_F, cells$II_A), bias(cells$IE_F, cells$IE_A), bias(cells$NII_F, cells$II_A - cells$IE_A),
           bias(cells$C888_D, cells$C888_A), bias(cells$C888_CF, cells$C888_A), bias(cells$REST_hat, cells$REST_A)),
  stringsAsFactors = FALSE)
write.csv(comp_tab, file.path(od, "s4_components.csv"), row.names = FALSE)
print(comp_tab, digits = 6, row.names = FALSE)

# regime rows: origin-observable RATE_O and EQ_O (REGIMES.md section 1a/1b; k_test/run_k_test.R section 4)
origins_idx <- 34:53
lab <- do.call(rbind, lapply(origins_idx, function(o) {
  d4 <- short[o] - short[o - 4L]; r4 <- P[o] / P[o - 4L] - 1
  data.frame(Origin = q[o], RATE_O = if (d4 > .5) "rising" else if (d4 < -.5) "falling" else "little change",
             EQ_O = if (r4 > .10) "bull" else if (r4 < -.05) "bear" else "neutral", stringsAsFactors = FALSE)
}))
stopifnot(identical(lab$Origin, by_origin$Origin))
reg_rows <- do.call(rbind, lapply(c("RATE_O", "EQ_O"), function(ax) do.call(rbind, lapply(unique(lab[[ax]]), function(lv) {
  org <- lab$Origin[lab[[ax]] == lv]; d <- cells[cells$Origin %in% org, ]; bo <- by_origin[by_origin$Origin %in% org, ]
  data.frame(Axis = ax, Level = lv, Origins = length(org), Origin_list = paste(org, collapse = ";"),
    D_below_F_MAE_origins = sum(bo$D_MAE < bo$F_MAE), CF_below_F_MAE_origins = sum(bo$CF_MAE < bo$F_MAE),
    Cells = nrow(d), F_MAE = mae(d$PPNR_F, d$PPNR_A), D_MAE = mae(d$PPNR_D, d$PPNR_A), CF_MAE = mae(d$PPNR_CF, d$PPNR_A),
    stringsAsFactors = FALSE) }))))
write.csv(reg_rows, file.path(od, "s4_regimes_descriptive.csv"), row.names = FALSE)
write.csv(lab, file.path(od, "s4_origin_regime_labels.csv"), row.names = FALSE)
print(reg_rows, digits = 5, row.names = FALSE)

writeLines(c(sprintf("rule1_mae_D_lt_F_ref: %s", r1), sprintf("rule2_mape_D_lt_F_ref: %s", r2),
             sprintf("rule3_loyo_all_negative: %s", r3), sprintf("rule4_D_below_CF_mae_and_mape: %s", r4),
             sprintf("selected: %s", selected)), file.path(od, "s4_rule_result.txt"))
writeLines(log_lines, file.path(od, "s4_score_console.txt"))
cat("\nS4 done. selected =", selected, "\n")

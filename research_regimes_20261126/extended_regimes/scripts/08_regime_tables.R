# 08_regime_tables.R -- finding tables by regime for (a) all 32 origins, (b) the original 20, (c) the new 12, at W = 20;
# and the frozen W = 32 table for the same 20 origins for comparison. Writes regime_summary_extended.csv and
# regime_tables_extended.md (tables are generated here so no number is typed by hand).
#
# Run from the repository root:
#   Rscript --vanilla research_regimes_20261126/extended_regimes/scripts/08_regime_tables.R

suppressWarnings(source("research_regimes_20261126/extended_regimes/scripts/05_ext_engine.R"))  # for regime_labels_w
w20 <- read.csv(file.path(E, "origin_findings_extended.csv"))
w32 <- read.csv("research_regimes_20261126/training_diagnosis/origin_findings.csv")
# W=32 comparison: take the same ZERO/HIKE labels from the engine's regime function (rate level is origin-observable)
lab32 <- do.call(rbind, lapply(34:53, regime_labels_w))
w32 <- merge(w32[, c("origin", "origin_index", "miss_NIR", "err_NIR", "err_NIE", "err_NII", "err_II", "err_IE",
                     "T1_closure", "T1b_closure", "T3_closure", "T4_closure", "T4b_closure", "T5_gdp_term",
                     "T6_anchor_term", "T7_ar_share_of_NIE_error", "T8_comp_share_real", "T8_hold", "T5_harmful",
                     "T6_harmful", "T1_hold", "T1b_hold", "T3_hold_structure", "T4_hold", "T4b_hold", "T7_hold",
                     "T9_hold_net_small", "T5b_hold_both_negative", "T5b_gdp_coef_2pct", "T2_top_line")],
             lab32, by = c("origin", "origin_index"), sort = FALSE)
w32$origin_set <- "original20_W32"
w32$T8c_hold_bridge_only_better <- NA; w32$T8c_bridge_only_error <- NA
w32$err_NII <- w32$err_NII
w32$wage_flagged <- FALSE

TESTS <- list(
  T1 = c("T1_hold", "T1_closure", "scale closure>=0.25"),
  T1b = c("T1b_hold", "T1b_closure", "trailing-growth closure>=0.25"),
  T3 = c("T3_hold_structure", "T3_closure", "|structure share|<0.5"),
  T4 = c("T4_hold", "T4_closure", "realized equity closure>=0.10"),
  T4b = c("T4b_hold", "T4b_closure", "trailing-mean equity closure>=0.10"),
  T5 = c("T5_harmful", "T5_gdp_term", "GDP term harmful"),
  T5b = c("T5b_hold_both_negative", "T5b_gdp_coef_2pct", "GDP coef negative (both)"),
  T6 = c("T6_harmful", "T6_anchor_term", "anchor harmful"),
  T7 = c("T7_hold", "T7_ar_share_of_NIE_error", "AR share>=0.5"),
  T8 = c("T8_hold", "T8_comp_share_real", "comp ratio within 0.05 & bridge beats AR"),
  T8c = c("T8c_hold_bridge_only_better", "T8c_bridge_only_error", "bridge-only beats frozen NIE"),
  T9 = c("T9_hold_net_small", "err_NII", "net NII small")
)
# OO axes and HS axes (from REGIMES.md; ZERO and HIKE added by PREREGISTRATION.md section 3)
AXES <- c(RATE_O = "Rate (OO)", EQ_O = "Equity (OO)", BS_O = "Balance sheet (OO)", CYC_O = "Cycle (OO)",
          ZERO_O = "Zero-rate, origin rate<0.5% (OO)", HIKE_CAL = "2015-18 hiking window (OO, calendar)",
          RATE_R = "Rate (HS)", EQ_R = "Equity (HS)", BS_R = "Balance sheet (HS)", CYC_R = "Cycle (HS)",
          ZERO_R = "Zero-rate, window mean<0.5% (HS)")
LEVEL_NAME <- function(v, x) {
  if (is.logical(x)) return(ifelse(x, c(ZERO_O = "zero-rate", ZERO_R = "zero-rate", HIKE_CAL = "hiking window")[v],
                                   c(ZERO_O = "not zero-rate", ZERO_R = "not zero-rate", HIKE_CAL = "other")[v]))
  x
}

fmt_cell <- function(holds, n, med) {
  if (n == 0) return("-")
  sprintf("%d/%d (%s)", holds, n, if (is.na(med)) "-" else formatC(med, format = "f", digits = 2))
}

table_for <- function(df, set_name, basis_note) {
  rows <- list(); csv <- list()
  for (ax in names(AXES)) {
    levels_here <- if (ax %in% c("ZERO_O", "ZERO_R", "HIKE_CAL")) c(TRUE, FALSE) else unique(df[[ax]])
    for (lv in levels_here) {
      sel <- df[[ax]] == lv
      n <- sum(sel)
      rec <- data.frame(set = set_name, axis = ax, level = as.character(LEVEL_NAME(ax, lv)), n = n, stringsAsFactors = FALSE)
      cells <- character()
      for (tn in names(TESTS)) {
        hold_col <- TESTS[[tn]][1]; val_col <- TESTS[[tn]][2]
        if (!hold_col %in% names(df) || all(is.na(df[[hold_col]]))) {
          cells <- c(cells, "-"); rec[[paste0(tn, "_holds")]] <- NA; rec[[paste0(tn, "_median")]] <- NA; next
        }
        h <- sum(df[[hold_col]][sel], na.rm = TRUE)
        m <- median(df[[val_col]][sel], na.rm = TRUE)
        if (tn == "T5b") m <- median(df$T5b_gdp_coef_2pct[sel], na.rm = TRUE)
        cells <- c(cells, fmt_cell(h, n, m))
        rec[[paste0(tn, "_holds")]] <- h; rec[[paste0(tn, "_median")]] <- m
      }
      rows[[length(rows) + 1L]] <- c(paste0(AXES[[ax]], ": ", rec$level), as.character(n), cells)
      csv[[length(csv) + 1L]] <- rec
    }
  }
  header <- c("Level", "n", names(TESTS))
  md <- c(paste0("**", set_name, "** — ", basis_note), "",
          paste0("| ", paste(header, collapse = " | "), " |"),
          paste0("|", paste(rep("---", length(header)), collapse = "|"), "|"))
  for (r in rows) md <- c(md, paste0("| ", paste(r, collapse = " | "), " |"))
  list(md = md, csv = do.call(rbind, csv))
}

# all-origin counts and sizes for the overall line
overall <- function(df, label) {
  out <- sapply(names(TESTS), function(tn) {
    hold_col <- TESTS[[tn]][1]
    if (!hold_col %in% names(df) || all(is.na(df[[hold_col]]))) return(NA_character_)
    sprintf("%d/%d", sum(df[[hold_col]], na.rm = TRUE), sum(!is.na(df[[hold_col]])))
  })
  c(set = label, out)
}

w20$origin_set <- factor(w20$origin_set)
sets <- list(
  all32 = list(df = w20, name = "All 32 origins, W=20 (2014 Q2 - 2022 Q1)"),
  orig20 = list(df = w20[w20$origin_set == "original20", ], name = "Original 20 origins, W=20 (2017 Q2 - 2022 Q1)"),
  new12 = list(df = w20[w20$origin_set == "new12", ], name = "New 12 origins, W=20 (2014 Q2 - 2017 Q1)"),
  orig20_W32 = list(df = w32, name = "Original 20 origins, frozen W=32 (for comparison)")
)
md_all <- c("# Regime finding tables (generated by 08_regime_tables.R)", "",
            "Each cell: origins holding the test / origins at the level (median size, bn or as stated).", "")
csv_all <- list()
for (s in names(sets)) {
  nm <- sets[[s]]$name
  df <- sets[[s]]$df
  note <- if (s == "orig20_W32") "frozen specification, window 32; zero-rate and hiking labels from the same origin data"
          else "diagnostic replay, window 20 (not the frozen specification)"
  tb <- table_for(df, s, note)
  md_all <- c(md_all, paste0("## ", nm), "", tb$md, "")
  csv_all[[s]] <- tb$csv
}
ovl <- do.call(rbind, lapply(names(sets), function(s) overall(sets[[s]]$df, s)))
md_all <- c(md_all, "## Overall holds (all origins in the set)", "",
            paste0("| set | ", paste(names(TESTS), collapse = " | "), " |"),
            paste0("|", paste(rep("---", length(TESTS) + 1L), collapse = "|"), "|"),
            apply(ovl, 1L, function(r) paste0("| ", paste(r, collapse = " | "), " |")), "")
writeLines(md_all, file.path(E, "regime_tables_extended.md"))
write.csv(do.call(rbind, csv_all), file.path(E, "regime_summary_extended.csv"), row.names = FALSE)
cat("written regime_tables_extended.md and regime_summary_extended.csv\n")
cat(md_all, sep = "\n")

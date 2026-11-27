# freeze_step5.R -- step 5, part 1: freeze the 2024 Q2 nine-quarter forecasts and record SHA-256 hashes.
# Runs only AFTER decision.md and rule_result.txt exist. Does NOT open the 2024 Q3+ outcome file.
#   Rscript research_regimes_20261126/model_2024Q2/nni_direct_test/scripts/freeze_step5.R
od <- "research_regimes_20261126/model_2024Q2/nni_direct_test"
stopifnot(dir.exists(od), file.exists(file.path(od, "decision.md")), file.exists(file.path(od, "PREREGISTRATION.md")))
stopifnot(!file.exists(file.path(od, "sha256.txt")))   # freeze once

res <- readLines(file.path(od, "rule_result.txt"))
sel <- sub("^selected: ", "", res[grepl("^selected: ", res)])
stopifnot(length(sel) == 1L, sel == "F")   # this run selected F; the frozen selected path is F's nine rows

# ---- F: the selected model's frozen 2024 Q2 path (pinned source rows, as in k_test/freeze_selected.R) ----
src_path <- "research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv"
lines <- readLines(src_path)
hdr <- lines[1]
stopifnot(hdr == "\"Model\",\"Date\",\"II\",\"IE\",\"NIR\",\"NIE\"")
keep <- lines[startsWith(lines, "\"GDP, credit and labor vintages\",")]
stopifnot(length(keep) == 9L)
out_F <- file.path(od, "frozen_F_2024Q2.csv")
writeLines(c(hdr, keep), out_F)
fz <- read.csv(out_F)
cum_F <- sum(fz$II - fz$IE + fz$NIR - fz$NIE)
stopifnot(identical(as.character(fz$Date), c("2024-09-30", "2024-12-31", "2025-03-31", "2025-06-30", "2025-09-30",
                                             "2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30")),
          all(is.finite(as.matrix(fz[c("II", "IE", "NIR", "NIE")]))),
          abs(cum_F - 30.2324526978073) < 1e-6)

# ---- N1: the candidate's 2024 Q2 path, frozen for the descriptive informational section only ----
source("research_training_20261122/followup/origin_model.R")
source("research_training_20261122/followup/alfred_control_inputs.R")
source(file.path(od, "scripts/nni_n1_functions.R"))
tg24 <- seq(as.Date("2024-10-01"), by = "quarter", length.out = 9L) - 1L
pf <- precompute(62L, tg24, origin_controls = quarterly_controls(62L))$Forecast
n1 <- n1_nni_forecast(62L)$fc
stopifnot(length(n1) == 9L, all(is.finite(n1)))
frz_N1 <- data.frame(Model = "N1 (direct NNI, F driver set)", Date = as.character(pf$Date),
                     II = pf$II, IE = pf$IE, NIR = pf$NIR, NIE = pf$NIR - n1, NNI = n1,
                     PPNR = pf$II - pf$IE + n1, stringsAsFactors = FALSE)
out_N1 <- file.path(od, "frozen_N1_2024Q2.csv")
write.csv(frz_N1, out_N1, row.names = FALSE)
cum_N1 <- sum(frz_N1$PPNR)
# Cross-check: N1 path must equal F's II/IE/NIR (NII and NIR unchanged) to 1e-8 against the pinned F rows.
stopifnot(max(abs(frz_N1$II - fz$II)) < 1e-8, max(abs(frz_N1$IE - fz$IE)) < 1e-8, max(abs(frz_N1$NIR - fz$NIR)) < 1e-8)

sha <- function(p) strsplit(system2("shasum", c("-a", "256", p), stdout = TRUE), " +")[[1L]][1L]
files <- c("research_regimes_20261126/model_2024Q2/SPEC_V2.md",
           file.path(od, "PREREGISTRATION.md"),
           file.path(od, "decision.md"),
           file.path(od, "rule_result.txt"),
           file.path(od, "reproduction_checks.txt"),
           file.path(od, "CUTOFF_LOG.md"),
           file.path(od, "scores_pooled.csv"),
           out_F, out_N1,
           src_path,
           file.path(od, "scripts/run_nni_test.R"),
           file.path(od, "scripts/nni_n1_functions.R"),
           file.path(od, "scripts/freeze_step5.R"),
           "research_regimes_20261126/model_2024Q2/k_test/frozen_F_2024Q2.csv")
rec <- c("# SHA-256 record: N1 vs F training decision and frozen 2024 Q2 forecasts (nni_direct_test, step 5)",
         "# Selected model: F (GDP, credit and labor vintages). N1 not selected (decision.md).",
         "# Format: sha256  path",
         paste0(vapply(files, sha, ""), "  ", files))
writeLines(rec, file.path(od, "sha256.txt"))
cat(rec, sep = "\n")
cat(sprintf("\nFrozen F 2024 Q2 cumulative 9Q PPNR = %.10f bn (pinned 30.2324526978073)\n", cum_F))
cat(sprintf("Frozen N1 2024 Q2 cumulative 9Q PPNR = %.10f bn (descriptive; not selected)\n", cum_N1))
cat("Outcome file NOT opened in this step.\n")

# freeze_selected.R -- freeze the selected model's 2024 Q2 forecast and record SHA-256 hashes.
# Run from the repository root AFTER run_k_test.R and decision.md exist.
# Reads no 2024 Q3+ outcome. The informational score is handled separately.
#   Rscript research_regimes_20261126/model_2024Q2/k_test/freeze_selected.R
od <- "research_regimes_20261126/model_2024Q2/k_test"
stopifnot(dir.exists(od), file.exists(file.path(od, "decision.md")))

res <- readLines(file.path(od, "rule_result.txt"))
sel <- sub("^selected: ", "", res[grepl("^selected: ", res)])
stopifnot(length(sel) == 1L, sel == "F")   # this run selected F; the frozen path is F's nine rows

src_path <- "research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv"
lines <- readLines(src_path)
hdr <- lines[1]
stopifnot(hdr == "\"Model\",\"Date\",\"II\",\"IE\",\"NIR\",\"NIE\"")
keep <- lines[startsWith(lines, "\"GDP, credit and labor vintages\",")]
stopifnot(length(keep) == 9L)
out_csv <- file.path(od, "frozen_F_2024Q2.csv")
writeLines(c(hdr, keep), out_csv)

# Re-read the frozen file and check the cumulative PPNR and the nine target dates.
fz <- read.csv(out_csv)
cum_ppnr <- sum(fz$II - fz$IE + fz$NIR - fz$NIE)
dates <- as.character(fz$Date)
stopifnot(identical(dates, c("2024-09-30", "2024-12-31", "2025-03-31", "2025-06-30", "2025-09-30",
                             "2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30")),
          all(is.finite(as.matrix(fz[c("II", "IE", "NIR", "NIE")]))),
          abs(cum_ppnr - 30.2324526978073) < 1e-6)

sha <- function(p) {
  r <- system2("shasum", c("-a", "256", p), stdout = TRUE)
  strsplit(r, " +")[[1L]][1L]
}
rec <- c(
  "# SHA-256 record: 2024 Q2 K-vs-F training decision and frozen selected forecast (SPEC_V2)",
  "# Selected model: F (GDP, credit and labor vintages). K not selected (decision.md).",
  "# Format: sha256  path",
  paste0(sha("research_regimes_20261126/model_2024Q2/SPEC_V2.md"), "  research_regimes_20261126/model_2024Q2/SPEC_V2.md"),
  paste0(sha(file.path(od, "decision.md")), "  ", file.path(od, "decision.md")),
  paste0(sha(out_csv), "  ", out_csv),
  paste0(sha(src_path), "  ", src_path, "   (source rows; pinned in final_test_protocol/TEST_PROTOCOL.md section 2)"),
  paste0(sha(file.path(od, "run_k_test.R")), "  ", file.path(od, "run_k_test.R")),
  paste0(sha(file.path(od, "freeze_selected.R")), "  ", file.path(od, "freeze_selected.R")),
  paste0(sha(file.path(od, "reproduction_checks.txt")), "  ", file.path(od, "reproduction_checks.txt")),
  paste0(sha(file.path(od, "rule_result.txt")), "  ", file.path(od, "rule_result.txt")),
  paste0(sha(file.path(od, "CUTOFF_LOG.md")), "  ", file.path(od, "CUTOFF_LOG.md")))
writeLines(rec, file.path(od, "sha256.txt"))
cat(rec, sep = "\n")
cat(sprintf("\nFrozen F 2024 Q2 cumulative 9Q PPNR = %.10f bn\n", cum_ppnr))

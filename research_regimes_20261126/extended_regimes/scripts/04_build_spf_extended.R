# 04_build_spf_extended.R -- SPF Median TBILL vintages for the 2014 Q2 - 2017 Q1 origins, rebuilt the same way
# as Prepare_PPNR_spf_training.R (frozen), then checked against the 20 archived rows.
#
# Inputs (raw, downloaded by the log in inputs/download_log.csv):
#   inputs/raw/philly_spf_tbill/Median_TBILL_Level.xlsx   (Philadelphia Fed SPF, median level)
#   inputs/raw/philly_spf_tbill/spf-release-dates.txt     (Philadelphia Fed SPF deadline and news-release dates)
# Outputs:
#   inputs/spf_treasury_median_2014Q2_2017Q1.csv           (12 new origins, Released = news-release date)
#   inputs/spf_treasury_median_extended.csv                 (new 12 + archived 20 + 2024 Q2, for the engine)
# Run from the repository root:
#   Rscript --vanilla research_regimes_20261126/extended_regimes/scripts/04_build_spf_extended.R

suppressMessages(library(readxl))
E <- "research_regimes_20261126/extended_regimes"
raw <- file.path(E, "inputs/raw/philly_spf_tbill")

# --- release calendar: same regex as Prepare_PPNR_spf_training.R, news-release date (second date) ----------
dates <- readLines(file.path(raw, "spf-release-dates.txt"), warn = FALSE)
pattern <- "^[[:space:]]*(?:([0-9]{4})[[:space:]]+)?Q([1-4])[[:space:]]+([0-9/]+)[*]*[[:space:]]+([0-9/]+)"
matched <- regmatches(dates, regexec(pattern, dates, perl = TRUE))
survey_year <- NA_integer_
calendar <- do.call(rbind, lapply(matched[lengths(matched) > 0L], function(line) {
  if (nzchar(line[2L])) survey_year <<- as.integer(line[2L])
  data.frame(Year = survey_year, Quarter = as.integer(line[3L]),
             Deadline = as.Date(line[4L], "%m/%d/%y"), Released = as.Date(line[5L], "%m/%d/%y"))
}))
cat("release calendar rows parsed:", nrow(calendar), "\n")

# --- median TBILL level --------------------------------------------------------------------------------
med <- read_excel(file.path(raw, "Median_TBILL_Level.xlsx"))
cols <- paste0("TBILL", c(3:6, LETTERS[1:4]))
read_cols <- function(d) {
  d <- as.data.frame(d)
  d[cols] <- lapply(d[cols], function(v) suppressWarnings(as.numeric(v)))
  d
}
med <- read_cols(med)

# --- archived 20 origins (2017 Q2 - 2022 Q1): check the rebuild against the frozen file -----------------
archived <- read.csv("data_splits/spf_training/spf_treasury_vintages.csv")
arch_cal <- calendar[match(paste(archived$Year, archived$Quarter), paste(calendar$Year, calendar$Quarter)), ]
stopifnot(!anyNA(arch_cal$Released))
arch_rebuild <- med[match(paste(archived$Year, archived$Quarter), paste(med$YEAR, med$QUARTER)), cols]
max_abs_arch <- max(abs(as.matrix(arch_rebuild) - as.matrix(archived[cols])))
released_match <- identical(as.character(arch_cal$Released), as.character(archived$Released))
cat("archived check: max |rebuild - frozen| =", max_abs_arch, "; release dates identical =", released_match, "\n")
stopifnot(max_abs_arch == 0, released_match)

# --- new origins 2014 Q2 - 2017 Q1 ------------------------------------------------------------------------
key <- function(y, qq) y * 4L + qq
new_cal <- calendar[key(calendar$Year, calendar$Quarter) >= key(2014L, 2L) &
                    key(calendar$Year, calendar$Quarter) <= key(2017L, 1L), ]
new_cal <- new_cal[order(new_cal$Year, new_cal$Quarter), ]
stopifnot(nrow(new_cal) == 12L, !anyNA(new_cal$Released))
new_rows <- med[match(paste(new_cal$Year, new_cal$Quarter), paste(med$YEAR, med$QUARTER)), cols]
stopifnot(!anyNA(new_rows))
new_out <- data.frame(Year = new_cal$Year, Quarter = new_cal$Quarter,
                      Released = as.character(new_cal$Released), new_rows, check.names = FALSE)
write.csv(new_out, file.path(E, "inputs/spf_treasury_median_2014Q2_2017Q1.csv"), row.names = FALSE)

# --- extended file for the engine: new 12 + archived 20 + 2024 Q2 (the frozen 2024 Q2 row) ---------------
latest <- read.csv("research_training_20261122/followup/spf_2024Q2.csv")
ext <- rbind(new_out,
             data.frame(Year = archived$Year, Quarter = archived$Quarter, Released = archived$Released,
                        archived[cols], check.names = FALSE),
             latest[names(new_out)])
ext$Origin <- paste(ext$Year, paste0("Q", ext$Quarter))
stopifnot(!anyDuplicated(ext$Origin), nrow(ext) == 33L)
write.csv(ext, file.path(E, "inputs/spf_treasury_median_extended.csv"), row.names = FALSE)
cat("written: spf_treasury_median_2014Q2_2017Q1.csv (", nrow(new_out), "rows ) and spf_treasury_median_extended.csv (", nrow(ext), "rows )\n")
print(new_out[, c("Year", "Quarter", "Released", "TBILL3", "TBILL4", "TBILLA")])

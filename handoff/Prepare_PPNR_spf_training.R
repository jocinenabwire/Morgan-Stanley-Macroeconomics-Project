# First argument is a directory with the three source files listed in the report.
# Only survey vintages from the twenty approved training origins are exported.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 1L)
source_dir <- args[[1L]]
outdir <- file.path("data_splits", "spf_training")
dir.create(outdir, recursive = TRUE, showWarnings = FALSE)

dates <- readLines(file.path(source_dir, "release_dates.txt"), warn = FALSE)
pattern <- "^[[:space:]]*(?:([0-9]{4})[[:space:]]+)?Q([1-4])[[:space:]]+([0-9/]+)[*]*[[:space:]]+([0-9/]+)"
matched <- regmatches(dates, regexec(pattern, dates, perl = TRUE))
survey_year <- NA_integer_
calendar <- lapply(matched[lengths(matched) > 0L], function(line) {
  if (nzchar(line[2L])) survey_year <<- as.integer(line[2L])
  data.frame(Year = survey_year, Quarter = as.integer(line[3L]),
             Released = as.Date(line[5L], "%m/%d/%y"))
})
calendar <- do.call(rbind, calendar)
keep <- with(calendar, Year * 4L + Quarter >= 2017L * 4L + 2L &
               Year * 4L + Quarter <= 2022L * 4L + 1L)
calendar <- calendar[keep, ]
stopifnot(nrow(calendar) == 20L, !anyNA(calendar$Released))
read_spf <- function(series) {
  d <- readxl::read_excel(file.path(source_dir, paste0(series, ".xlsx")))
  d <- d[match(with(calendar, 4L * Year + Quarter), 4L * d$YEAR + d$QUARTER), ]
  result <- as.data.frame(d[paste0(series, c(3:6, LETTERS[1:4]))])
  result[] <- lapply(result, as.numeric)
  stopifnot(!anyNA(result))
  result
}
bill <- read_spf("TBILL")
bond <- read_spf("TBOND")
write.csv(cbind(calendar, bill, bond), file.path(outdir, "spf_treasury_vintages.csv"), row.names = FALSE)

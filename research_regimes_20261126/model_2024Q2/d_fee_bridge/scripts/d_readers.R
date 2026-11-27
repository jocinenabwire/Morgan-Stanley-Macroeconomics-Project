# d_readers.R -- bounded streaming reader for CSVs with multi-line quoted fields.
# Consumes ONE record at a time and stops on (and includes) the record whose date_field equals stop_value.
read_until <- function(path, date_field, stop_value) {
  con <- file(path, open = "r"); on.exit(close(con))
  nm <- scan(text = readLines(con, n = 1L), what = "", sep = ",", quiet = TRUE)
  rows <- list(); k <- 0L
  repeat {
    r <- read.table(con, nrows = 1L, sep = ",", quote = "\"", colClasses = "character",
                    na.strings = character(0), comment.char = "", header = FALSE, col.names = nm,
                    check.names = FALSE, stringsAsFactors = FALSE, fill = FALSE)
    if (nrow(r) == 0L) stop("stop value not found before EOF: ", stop_value)
    k <- k + 1L
    rows[[k]] <- r
    if (r[[date_field]] == stop_value) break
  }
  list(data = do.call(rbind, rows), records = k)
}

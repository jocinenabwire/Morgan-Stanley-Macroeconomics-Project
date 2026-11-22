# Credit and labor control histories with known vintage dates.
vintages <- read.csv(file.path(out, "alfred_controls_vintages.csv"))
stopifnot(all(vintages$Observation_date < vintages$Vintage_date), !anyDuplicated(vintages[1:3]),
          max(vintages$Vintage_date) == "2024-06-30",
          max(vintages$Observation_date) <= "2024-06-30")

quarterly_controls <- function(o) {
  rows <- vintages[vintages$Vintage_date == format(date[o], "%Y-%m-%d"), ]
  compute <- function(id) {
    z <- rows[rows$Series == id, ]
    dates <- quarter(z$Observation_date)
    enough <- table(dates)[intersect(q[seq_len(o - 1L)], dates)]
    size <- c(NFCICREDIT = 12L, JTSJOL = 3L, UNEMPLOY = 3L, CIU202520A000000I = 1L)
    stopifnot(all(enough >= size[[id]]))
    ans <- tapply(z$Value, dates, mean)
    stopifnot(length(ans) > 30L)
    ans
  }
  credit <- compute("NFCICREDIT")
  vacancies <- compute("JTSJOL")
  unemployed <- compute("UNEMPLOY")
  wages <- compute("CIU202520A000000I")
  ratio <- log(vacancies / unemployed[names(vacancies)])
  wage_growth <- 100 * (wages / lagged(wages, 4L) - 1)
  g <- q[seq_len(o)]
  ans <- data.frame(Credit = unname(credit[g]), Vacancies = unname(ratio[g]),
                    Wages = unname(wage_growth[g]))
  # Last aligned control row is never used. Prior-quarter rows used in
  # estimation and projection must all be complete for the recorded vintage.
  if (!all(is.finite(as.matrix(head(ans, -1L))))) {
    incomplete <- g[head(!complete.cases(ans), -1L)]
    stop("Incomplete as-of data for ", q[o], ": ", paste(incomplete, collapse = ", "))
  }
  ans
}

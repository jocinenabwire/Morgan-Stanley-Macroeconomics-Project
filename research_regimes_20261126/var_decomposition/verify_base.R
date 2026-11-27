# Independent R implementation of the main one-lag training fit and episode MA-convolution.
args <- commandArgs(trailingOnly = FALSE)
script <- sub("^--file=", "", args[grepl("^--file=", args)])
folder <- dirname(normalizePath(script))

d <- read.csv(file.path(folder, "quarterly_inputs.csv"))
y <- cbind(as.matrix(d[c("GDP", "Equity", "Credit")]),
           as.matrix(d[c("NIR", "NIE")]) / d$Assets * 10000)
quarters <- as.integer(sub(".+Q", "", d$quarter))
dets <- cbind(1, quarters == 2, quarters == 3, quarters == 4, d$lagged_rate_change)
x <- cbind(dets[-1, ], head(y, -1))
b <- matrix(0, ncol(x), ncol(y))
for (i in seq_len(ncol(y))) {
  take <- if (i <= 3) 1:8 else 1:10
  b[take, i] <- qr.coef(qr(x[1:61, take]), y[2:62, i])
}
e <- y[-1, ] - x %*% b
p <- t(chol(crossprod(e[1:61, ]) / 61))
a <- t(b[6:10, ])
j <- rbind(c(0, 0, 0, 1, 0), c(0, 0, 0, 0, 1), c(0, 0, 0, 1, -1))
power <- function(x, n) {
  value <- diag(nrow(x))
  for (k in seq_len(n)) value <- value %*% x
  value
}
pick <- function(frame) {
  subset(frame, system == "A" & sample == "train" & lags == 1 &
           scale == "current_assets" & variant == "ols" & order == "baseline")
}
f <- pick(read.csv(file.path(folder, "fevd.csv")))
h <- pick(read.csv(file.path(folder, "historical_decomposition.csv")))
irf_file <- pick(read.csv(file.path(folder, "irf_estimates.csv")))
targets <- c("NIR", "NIE", "NNI")
shocks <- c(colnames(y), "Macro_total", "Firm_total")
fevd_max <- irf_max <- hd_max <- 0
for (lead in c(1, 4, 8)) {
  v <- Reduce("+", lapply(0:(lead - 1), function(n) (j %*% power(a, n) %*% p)^2))
  share <- 100 * v / rowSums(v)
  share <- cbind(share, rowSums(share[, 1:3]), rowSums(share[, 4:5]))
  ref <- with(subset(f, horizon == lead), estimate[match(
    as.vector(outer(targets, shocks, paste)), paste(target, shock))])
  fevd_max <- max(fevd_max, abs(share - matrix(ref, 3, 7)))
}
for (lead in 0:8) {
  irf <- j %*% power(a, lead) %*% p
  ref <- with(subset(irf_file, horizon == lead), estimate[match(
    as.vector(outer(targets, shocks[1:5], paste)), paste(target, shock))])
  irf_max <- max(irf_max, abs(irf - matrix(ref, 3, 5)))
}
for (episode in c("pandemic", "spent_test")) {
  values <- subset(h, window == episode)
  first <- match(values$quarter[1], d$quarter)
  last <- max(match(values$quarter, d$quarter))
  for (t in first:last) {
    components <- matrix(0, 3, 7)
    components[, 1] <- j %*% power(a, t - first + 1) %*% y[first - 1, ]
    for (s in first:t) {
      z <- j %*% power(a, t - s)
      components[, 1] <- components[, 1] + z %*% t(b[1:4, ]) %*% dets[s, 1:4]
      components[, 2] <- components[, 2] + z %*% b[5, ] * dets[s, 5]
      components[, 3:7] <- components[, 3:7] +
        z %*% p %*% diag(as.numeric(solve(p, e[s-1, ])))
    }
    obs <- subset(values, quarter == d$quarter[t])
    obs <- obs[match(targets, obs$target),
               c("base_no_rate", "rate", "GDP", "Equity", "Credit", "bank_1", "bank_2")]
    hd_max <- max(hd_max, abs(components - as.matrix(obs)))
  }
}
stopifnot(fevd_max < 1e-8, irf_max < 1e-8, hd_max < 1e-8)
cat(sprintf("Independent R %s check on System A, training VAR(1)\n", getRversion()))
cat(sprintf("FEVD at 1/4/8 max absolute discrepancy: %.3g percentage points\n", fevd_max))
cat(sprintf("IRF at 0–8 max absolute discrepancy: %.3g bp\n", irf_max))
cat(sprintf("Two HD episode convolutions max absolute discrepancy: %.3g bp\n", hd_max))

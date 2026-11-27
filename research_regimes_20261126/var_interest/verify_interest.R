# Independently reproduce selected Python results with base R.
args <- commandArgs(trailingOnly = TRUE)
folder <- if (length(args)) args[1] else "research_regimes_20261126/var_interest/results"
read_result <- function(name) read.csv(file.path(folder, paste0(name, ".csv")), check.names = FALSE)
same <- function(x, y, tol = 1e-7) {
  stopifnot(length(x) == length(y), all(is.finite(x)), all(is.finite(y)),
            max(abs(x - y)) < tol)
}
panel <- read_result("main_transformed_inputs")
full <- "BVAR:full:joint:main"
anchor <- "VAR:deposits:joint:main"
rate_names <- c("short", "slope", "basis")
balances <- c("asset_growth", "depository_bal", "loans", "securities",
              "trading_assets", "reverse_repo", "deposits", "repo",
              "other_borrowed", "trading_liab", "sub_debt", "liabilities")
spec_dates <- panel$quarter <= "2024Q2"
z <- panel[spec_dates & complete.cases(panel), ]
n <- nrow(z)
qtr <- factor(substr(z$quarter, 6, 6), levels = 1:4)
d <- model.matrix(~qtr, contrasts.arg = list(qtr = contr.treatment(4)))
target <- cbind(II = z$II[-1], IE = z$IE[-1], NII = z$NII[-1])

des <- cbind(d[-1, ], z[-n, c(rate_names, "deposits", "II", "IE")])
reg <- lm.fit(as.matrix(des), target)
sse <- colSums(reg$residuals ^ 2)
sst <- colSums(sweep(target, 2, colMeans(target)) ^ 2)
fit_stats <- read_result("fit_statistics")
compare <- fit_stats[fit_stats$model == anchor, ]
same(1 - sse / sst, compare$r2)
same(1 - sse / sst * (n - 2) / (n - 1 - ncol(des)), compare$adj_r2)
cat("Deposit VAR R-squared and adjusted R-squared independently reproduced.\n")

sd_n <- function(x) apply(x, 2, function(v) sqrt(mean((v - mean(v)) ^ 2)))
bayes <- function(x, y) {
  x <- as.matrix(x)
  y <- as.matrix(y)
  loc <- colMeans(x)
  loc[1] <- 0
  sc <- sd_n(x)
  sc[1] <- 1
  xx <- sweep(sweep(x, 2, loc), 2, sc, "/")
  prior <- diag(c(rep(0, 4), rep(1 / .3 ^ 2, ncol(xx) - 4)))
  dy <- colMeans(y)
  yy <- sweep(y, 2, dy)
  # Response SD cancels algebraically for the zero-mean prior.
  b <- solve(crossprod(xx) + prior, crossprod(xx, yy))
  b <- sweep(b, 1, sc, "/")
  b[1, ] <- b[1, ] + dy - drop(loc %*% b)
  b
}
names <- c(rate_names, balances, "II", "IE")
y <- as.matrix(z[, names])
x <- cbind(d[-1, ], y[-n, ])
rate_cols <- c(1:4, 5:7)
B <- matrix(0, ncol(x), ncol(y))
B[rate_cols, 1:3] <- bayes(x[, rate_cols], y[-1, 1:3])
B[, -(1:3)] <- bayes(x, y[-1, -(1:3)])
u <- y[-1, ] - x %*% B
L <- t(chol(crossprod(u) / nrow(u)))
A <- t(B[-(1:4), ])
resp <- L
cumulative <- L
variance <- matrix(0, 3, ncol(y))
W <- rbind(diag(ncol(y))[(ncol(y)-1):ncol(y), ],
           diag(ncol(y))[ncol(y)-1, ] - diag(ncol(y))[ncol(y), ])
fevd <- read_result("fevd")
for (h in 1:8) {
  if (h > 1) {
    resp <- A %*% resp
    cumulative <- cumulative + resp
  }
  variance <- variance + (W %*% cumulative) ^ 2
  if (h %in% c(1, 4, 8)) {
    value <- rowSums(variance[, 1:3]) / rowSums(variance)
    compare <- with(fevd, model == full & order == "baseline" & horizon == h &
                      type == "block" & shock == "rates")
    same(value, fevd$share[compare])
  }
}
irf <- read_result("irf")
for (h in c(0, 3)) {
  delta <- L[, 1]
  total <- delta
  for (i in seq_len(h)) {
    delta <- A %*% delta
    total <- total + delta
  }
  compare <- with(irf, model == full & order == "baseline" & lead == h & shock == "short")
  same(drop(W %*% total) / L[1, 1], irf$response_bp[compare])
}
cat("Full BVAR rate FEVD at h1/h4/h8 and normalized short-rate responses independently reproduced.\n")

fc <- read_result("rolling_forecasts")
fc <- fc[fc$model == full & fc$bridge == "frozen", ]
stopifnot(nrow(fc) == 180, max(fc$target) == "2024Q2",
          identical(sort(unique(fc$h)), 1:9))
same(fc$forecast_II - fc$forecast_IE, fc$forecast_NII)
same(fc$actual_II - fc$actual_IE, fc$actual_NII)
actual <- read_result("quarterly_bank_inputs")
for (horizon in c(1, 4)) {
  r <- fc[fc$h == horizon, ]
  same(r[["repeat"]], actual$NII[match(r$origin, actual$quarter)])
  same(r$actual_NII, actual$NII[match(r$target, actual$quarter)])
  score <- read_result("rolling_scores")
  score <- score[score$model == full & score$bridge == "frozen" &
                   score$scope == paste0("h", horizon), ]
  sse <- sum((r$forecast_NII - r$actual_NII) ^ 2)
  same(1 - sse / sum((r[["repeat"]] - r$actual_NII)^2), score$r2_vs_repeat)
  same(1 - sse / sum((r$damped - r$actual_NII)^2), score$r2_vs_damped)
}

# Reconstruct the first rolling forecast in standalone R from only the
# pre-origin rows. This checks the estimation/recursion/scaling boundary.
origin <- min(fc$origin)
past <- tail(panel[panel$quarter <= origin, ], 32)
yn <- as.matrix(past[, names])
tq <- factor(substr(past$quarter, 6, 6), levels = 1:4)
D <- model.matrix(~tq, contrasts.arg = list(tq = contr.treatment(4)))
nx <- nrow(yn)
X <- cbind(D[-1, ], yn[-nx, ])
rolling_B <- B * 0
rolling_B[rate_cols, 1:3] <- bayes(X[, rate_cols], yn[-1, 1:3])
rolling_B[, -(1:3)] <- bayes(X, yn[-1, -(1:3)])
future <- fc[fc$origin == origin, ]
historical_asset <- actual$total_assets[match(origin, actual$quarter)]
previous_asset <- actual$total_assets[match(origin, actual$quarter)-1]
starting <- actual$NII[match(origin, actual$quarter)] * 40000 /
  mean(c(historical_asset, previous_asset))
q_next <- as.integer(substr(future$target[1], 6, 6))
state <- drop(c(1, as.numeric(q_next == 2:4), yn[nx, ]) %*% rolling_B)
amount <- (starting + state[ncol(y)-1] - state[ncol(y)]) * historical_asset / 40000
same(amount, future$forecast_NII[1])
cat("Archived matched targets, benchmark scores and first origin-only dollar forecast reproduced.\n")

hist <- read_result("historical_decomposition")
same(hist$baseline_bp + hist$rate_effect + hist$balance_effect + hist$bank_effect, hist$actual_bp)
stopifnot(max(hist$quarter) == "2026Q3")
cat("All historical decompositions reconcile through 2026 Q3.\n")

for (cfg in list(c("interest", "VAR:deposits:joint:main", "NII", 20),
                 c("ppnr", "PPNR rates and credit", "PPNR", 26),
                 c("ppnr", "PPNR direct", "PPNR", 26))) {
  paths <- read_result(paste0("equity_", cfg[1], "_forecasts"))
  scores <- read_result(paste0("equity_", cfg[1], "_scores"))
  sub <- paths[paths$system == cfg[2] & paths$outcome == cfg[3] &
                 paths$bridge == "USD bn" & paths$index == "DJIA", ]
  stopifnot(!anyDuplicated(sub[c("origin", "h")]), max(sub$target) <= "2024Q2")
  for (h in c(1, 4)) {
    part <- sub[sub$h == h, ]
    stopifnot(nrow(part) == as.numeric(cfg[4]))
    out <- scores[scores$index == "DJIA" & scores$system == cfg[2] &
                    scores$outcome == cfg[3] & scores$bridge == "USD bn" &
                    scores$scope == paste0("h", h), ]
    sse <- sum((part$forecast - part$actual)^2)
    same(sqrt(sse / nrow(part)), out$rmse)
    same(1 - sse / sum((part$parent_forecast - part$actual)^2), out$r2_vs_parent)
  }
}
cat("DJIA NII and both PPNR comparisons independently reproduced on matched training targets.\n")

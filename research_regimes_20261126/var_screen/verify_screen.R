# Independent base-R verification of representative VAR rows.
args <- commandArgs(trailingOnly = TRUE)
out <- if (length(args)) args[1] else "stand_in"
ratios <- read.csv(file.path(out, "bank_ratios_bps.csv"), check.names = FALSE)
db <- if (length(args) > 1) args[2] else file.path(out, "stand_in_database")
long <- read.csv(file.path(db, "drivers_long.csv"))
meta <- read.csv(file.path(out, "driver_audit.csv"))
single <- read.csv(file.path(out, "results_single.csv"))
pairs <- read.csv(file.path(out, "results_pairs.csv"))
quarters <- paste0(substr(long$date, 1, 4), "Q", (as.integer(substr(long$date, 6, 7)) + 2) %/% 3)
qtr <- as.integer(substr(ratios$quarter, 6, 6))
season <- model.matrix(~ factor(qtr))
idx <- seq_len(nrow(ratios))

assert_close <- function(name, observed, expected, tol = 1e-8) {
  if (length(observed) == 0L || length(expected) == 0L ||
      !isTRUE(all.equal(as.numeric(observed), as.numeric(expected), tolerance = tol))) {
    stop(sprintf("%s. Observed %s, expected %s", name, observed, expected))
  }
}

driver <- function(id) {
  m <- meta[meta$variable_id == id, ]
  s <- long$variable_id == id
  x <- setNames(long$value[s], quarters[s])
  q <- c(paste0("2008Q", 1:4), ratios$quarter)
  x <- as.numeric(x[q])
  if (m$screen_transform == "diff") x <- c(NA, diff(x))
  if (m$screen_transform == "log_diff_pct") x <- c(NA, 100*diff(log(x)))
  lag <- m$publication_lag_quarters
  x <- c(rep(NA, lag), x)[seq_along(q)]
  tail(x, nrow(ratios))
}

estimate <- function(y, p, d, z, through) {
  n <- nrow(y)
  k <- ncol(y)
  x <- cbind(season, do.call(cbind, lapply(seq_len(p), function(l) {
    rbind(matrix(NA, l, k), y[seq_len(n-l), , drop = FALSE])
  })))
  kept <- complete.cases(cbind(x, y)) & idx <= through
  xt <- x[kept, , drop = FALSE]
  yt <- y[kept, , drop = FALSE]
  coef <- matrix(0, ncol(x), k)
  fixed <- seq_len(ncol(season))
  driver_cols <- c(fixed, as.vector(outer(seq_len(d), (seq_len(p)-1)*k, "+") + ncol(season)))
  coef[driver_cols, seq_len(d)] <- lm.fit(xt[, driver_cols, drop = FALSE], yt[, seq_len(d), drop = FALSE])$coefficients
  bank_cols <- seq.int(d+1, k)
  coef[, bank_cols] <- lm.fit(xt, yt[, bank_cols, drop = FALSE])$coefficients
  residuals <- yt - xt %*% coef
  obs <- as.vector(yt %*% z)
  sse <- sum((residuals %*% z)^2)
  sst <- sum((obs - mean(obs))^2)
  df <- nrow(xt) - ncol(xt)
  reduced <- lm.fit(xt[, c(fixed, setdiff(seq.int(ncol(season)+1, ncol(xt)), driver_cols))], obs)
  q <- d*p
  granger <- pf(((sum(reduced$residuals^2) - sse)/q)/(sse/df), q, df, lower.tail = FALSE)
  list(coefficients = coef, residuals = residuals, r2 = 1 - sse/sst,
       adjusted = 1 - (sse/sst)*(nrow(xt)-1)/df, pvalue = granger)
}

check_case <- function(ids, target, level_columns, p, change, z_bank) {
  frame <- if (length(ids) == 1) single else pairs
  form <- if (change) "change" else "level"
  record <- frame[frame$target == target & frame$candidates == paste(ids, collapse = " + ") &
                    frame$lags == p & frame$bank_form == form, ]
  stopifnot(nrow(record) == 1)
  d <- length(ids)
  level <- as.matrix(ratios[, level_columns, drop = FALSE])
  y <- cbind(sapply(ids, driver), if (change) rbind(NA, diff(level)) else level)
  z <- c(rep(0, d), z_bank)
  fit <- estimate(y, p, d, z, max(idx))
  label <- paste(target, paste(ids, collapse = " + "), form, paste("lag", p))
  assert_close(paste(label, "R2"), fit$r2, record$r2)
  assert_close(paste(label, "adjusted R2"), fit$adjusted, record$adj_r2)
  assert_close(paste(label, "Granger p"), fit$pvalue, record$granger_block_p)
  k <- ncol(y)
  co <- fit$coefficients
  vma <- array(0, c(k, k, 9))
  vma[, , 1] <- t(chol(crossprod(fit$residuals)/nrow(fit$residuals)))
  for (h in 2:9) {
    for (l in seq_len(min(h-1, p))) {
      A <- t(co[ncol(season) + (l-1)*k + seq_len(k), , drop = FALSE])
      vma[, , h] <- vma[, , h] + A %*% vma[, , h-l]
    }
  }
  irf <- t(vapply(1:9, function(i) as.vector(z %*% vma[, , i]), numeric(k)))
  if (change) irf <- apply(irf, 2, cumsum)
  for (h in c(1, 4, 8)) {
    share <- sum(irf[seq_len(h), seq_len(d), drop = FALSE]^2)/sum(irf[seq_len(h), ]^2)
    assert_close(paste(label, "FEVD h=", h), share, record[[paste0("fevd_block_h", h, "_level")]])
  }
  origins <- which(ratios$quarter >= "2017Q1" & ratios$quarter <= "2023Q2")
  stopifnot(length(origins) == 26)
  predictions <- vapply(origins, function(o) {
    local <- estimate(y, p, d, z, o)
    state <- y
    for (t in o + 1:4) {
      new_x <- c(season[t, ], as.vector(t(state[t-seq_len(p), , drop = FALSE])))
      state[t, ] <- new_x %*% local$coefficients
    }
    predicted <- as.vector(state[o + 1:4, , drop = FALSE] %*% z)
    if (change) predicted <- sum(level[o, ] * z_bank) + cumsum(predicted)
    predicted[c(1, 4)]
  }, numeric(2))
  target_level <- as.vector(level %*% z_bank)
  for (h in c(1, 4)) {
    r <- if (h == 1) 1 else 2
    score <- 1 - sum((predictions[r, ]-target_level[origins+h])^2) /
                 sum((target_level[origins]-target_level[origins+h])^2)
    assert_close(paste(label, "rolling R2 h=", h), score, record[[paste0("oos_r2_h", h, "_common")]])
  }
  cat("PASS", label, "in-sample R², adjusted R², Granger p, three FEVD horizons and rolling R² at both leads\n")
}

equity <- if ("nasdaq_return" %in% meta$variable_id) "nasdaq_return" else "nasdaq_return_qoq"
check_case(equity, "C888", "C888", 1, FALSE, 1)
check_case("ms_total_assets", "NNI", c("NIR", "NIE"), 2, TRUE, c(1, -1))
ranked_pairs <- pairs[!is.na(pairs$rank) & pairs$target == "PPNR" & pairs$rank == 1, ]
stopifnot(nrow(ranked_pairs) == 1)
check_case(c(ranked_pairs$candidate_1, ranked_pairs$candidate_2), "PPNR", "PPNR", 1, FALSE, 1)

rows <- !is.na(single$granger_bh_q)
assert_close("BH adjusted q", p.adjust(single$granger_block_p[rows], method = "BH"), single$granger_bh_q[rows])
assert_close("BY adjusted q", p.adjust(single$granger_block_p[rows], method = "BY"), single$granger_by_q[rows])
cat("PASS BH and BY adjustments agree with base R for", sum(rows), "tests\n")

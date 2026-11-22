# Historical stand-alone forecasts of specific income lines. Training only.
source("research_training_20261122/followup/origin_model.R")
level <- function(code) {
  x <- raw[[code]] / 1e6
  ifelse(endsWith(q, "Q1"), x, diff1(x))
}
block <- data.frame(
  Trading = level("BHCKA220"),
  Securities_brokerage = level("BHCKC886"),
  Investment_banking_advisory_underwriting = level("BHCKC888"),
  Fiduciary = level("BHCK4070")
)
block$Other_noninterest <- bank$NIR - rowSums(block)
stopifnot(all(is.finite(as.matrix(block))),
          max(abs(rowSums(block) - bank$NIR)) < 1e-10,
          max(abs(level("BHCK4079") - bank$NIR)) < 1e-10)
credit_spread <- m[["BBB corporate yield"]] - m[["10-year Treasury yield"]]
log_return <- diff1(100 * log(m[["Dow Jones Total Stock Market Index (Level)"]]))
leads <- 1:9
fee_line <- "Investment_banking_advisory_underwriting"
estimate <- function(z, o, x, force, direction) {
  obs <- tail(seq_len(o), 32L)
  growth <- diff1(100 * log(z[seq_len(o)]))
  predictors <- cbind(Intercept = 1, AR = lag1(growth)[obs], Driver = x[obs])
  beta <- lm.fit(predictors, growth[obs])$coefficients
  if (direction * beta["Driver"] < 0) {
    beta <- c(lm.fit(predictors[, 1:2], growth[obs])$coefficients, Driver = 0)
  }
  previous <- growth[o]
  future <- vapply(force, function(x) {
    previous <<- beta["Intercept"] + min(.75, max(-.75, beta["AR"])) * previous + beta["Driver"] * x
    previous
  }, 0.0)
  # A small average with recent fee levels limits extrapolation in recessions.
  .75 * z[o] * exp(cumsum(future) / 100) + .25 * mean(z[seq.int(o - 3L, o)])
}

model_origin <- function(o) {
  targets <- o + leads
  path <- precompute(o, date[targets])$Forecast
  origin <- q[o]
  idx <- seq_len(o)
  seasonal_mean <- function(x) {
    last_4 <- mean(tail(x[idx], 4L))
    standard <- vapply(targets, function(t) {
      same <- tail(which(substr(q[idx], 6L, 7L) == substr(q[t], 6L, 7L)), 4L)
      median(x[same] - vapply(same, function(s) mean(x[seq.int(s - 3L, s)]), 0.0))
    }, 0.0)
    last_4 + .5 * standard
  }
  anchored <- as.data.frame(lapply(block, seasonal_mean))
  fee <- block[[fee_line]]
  fee_growth <- median(fee[seq.int(o - 11L, o)] / fee[seq.int(o - 15L, o - 4L)] - 1)
  anchored[[fee_line]] <- mean(tail(fee[idx], 4L)) * (1 + fee_growth * (.85 * (1 - .85 ^ leads) / .15) / 4)

  # Quarterly company and rates are visible through the origin only.
  # Long credit spreads revert; the equity baseline is the known trailing mean.
  spread_recent <- tail(credit_spread[idx], 32L)
  center <- mean(spread_recent)
  x <- head(spread_recent, -1L) - center
  phi <- sum(x * (tail(spread_recent, -1L) - center)) / max(sum(x ^ 2), 1e-8)
  spread_future <- center + min(.93, max(0, phi)) ^ leads * (credit_spread[o] - center)
  d_spread <- diff1(credit_spread)
  credit_x <- lag1(d_spread)
  future_credit <- c(d_spread[o], head(diff(c(credit_spread[o], spread_future)), -1L))
  credit_model <- eq_model <- anchored
  credit_model[[fee_line]] <- estimate(fee, o, credit_x, future_credit, direction = -1)
  eq_model[[fee_line]] <- estimate(fee, o, log_return,
                                   rep(mean(tail(log_return[idx], 32L)), 9L), direction = 1)
  base_gross <- block[rep(o, 9L), ]
  modes <- list("Carry forward regulatory lines" = base_gross,
                "Disaggregated fee trend" = anchored,
                "Disaggregated credit-sensitive fees" = credit_model,
                "Disaggregated equity-sensitive fees" = eq_model)
  pct <- comp[idx] / (bank$NIR[idx] + bank$II[idx] - bank$IE[idx])
  share <- vapply(targets, function(t) {
    known <- tail(which(substr(q[idx], 6L, 7L) == substr(q[t], 6L, 7L)), 4L)
    .7 * median(tail(pct, 12L)) + .3 * median(pct[known])
  }, 0.0)
  write <- function(model, s, f, a) {
    data.frame(Model = model, Series = s, Origin = origin, Target = q[targets], Lead = leads,
               Forecast = f, Actual = a)
  }
  p0 <- with(path, II - IE + NIR - NIE)
  rows <- list(write("Vintage GDP and operating-cost bridge", "NIR", path$NIR, bank$NIR[targets]),
               write("Vintage GDP and operating-cost bridge", "PPNR", p0, train$PPNR[targets] / 1e6))
  compose <- function(name, income) {
    ppnr <- p0 + (1 - .25 * share) * (income - path$NIR)
    rbind(write(name, "NIR", income, bank$NIR[targets]),
          write(name, "PPNR", ppnr, train$PPNR[targets] / 1e6))
  }
  for (name in names(modes)) {
    x <- modes[[name]]
    line_forecasts <- lapply(names(block), function(k) write(name, k, x[[k]], block[[k]][targets]))
    rows <- c(rows, line_forecasts, list(compose(name, rowSums(x))))
    if (name != names(modes)[1L]) {
      rows <- c(rows, list(compose(paste("25% weight on", name), .75 * path$NIR + .25 * rowSums(x))))
    }
  }
  do.call(rbind, rows)
}
f <- do.call(rbind, lapply(34:53, model_origin))
stopifnot(max(f$Target) == "2024 Q2", all(is.finite(f$Forecast)))
f$AE <- abs(f$Forecast - f$Actual)
f$APE <- ifelse(abs(f$Actual) > 1e-8, 100 * f$AE / abs(f$Actual), NA_real_)
stats <- function(d, scope) do.call(rbind, lapply(split(d, list(d$Model, d$Series), drop = TRUE), function(z) {
  data.frame(Model = z$Model[1L], Series = z$Series[1L], Scope = scope,
             Cells = nrow(z), MAPE = mean(z$APE, na.rm = TRUE), MAE = mean(z$AE))
}))
z <- rbind(stats(f, "All 20"), stats(subset(f, Lead >= 7L), "All 20 Q7–9"),
           stats(subset(f, Origin >= "2020 Q3"), "Later seven"))
shares <- data.frame(Series = names(block), Mean_share_pct = colMeans(100 * block / bank$NIR),
                     Latest_USD_bn = as.numeric(block[62L, ]), Training_mean_USD_bn = colMeans(block))
write.csv(z, file.path(out, "revenue_line_scores.csv"), row.names = FALSE)
write.csv(f, file.path(out, "revenue_line_forecasts.csv"), row.names = FALSE)
write.csv(shares, file.path(out, "revenue_line_composition.csv"), row.names = FALSE)
print(shares, row.names = FALSE, digits = 4)
print(subset(z, Series == "PPNR" & Scope == "All 20"), digits = 5, row.names = FALSE)

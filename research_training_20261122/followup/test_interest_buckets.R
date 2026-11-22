# Compare exposure-weighted loan/market funding models with aggregate gross ratios.
source("research_training_20261122/followup/origin_model.R")
source(file.path(out, "alfred_control_inputs.R"))
reported <- function(code) {
  x <- raw[[code]] / 1e6
  ifelse(endsWith(q, "Q1"), x, diff1(x))
}
pos <- function(label) b[[label]] / 1e6
credit_spread <- m[["BBB corporate yield"]] - m[["10-year Treasury yield"]]
vol <- log(m[["Market Volatility Index (Level)"]])

income <- data.frame(Reverse_repo = reported("BHCK4020"), Cash = reported("BHCK4115"),
                     Trading_assets = reported("BHCK4069"))
income$Other_income <- bank$II - rowSums(income)
expense <- data.frame(Repo = reported("BHCK4180"),
                      Wholesale = reported("BHCK4185") + reported("BHCK4398"),
                      Sub_debt = reported("BHCK4397"))
expense$Deposits <- bank$IE - rowSums(expense)
income_balances <- data.frame(Reverse_repo = pos("Reverse repos"),
                              Cash = pos("Interest-bearing balances US") + pos("Interest-bearing balances foreign"),
                              Trading_assets = pos("Trading assets"))
income_balances$Other_income <- assets - rowSums(income_balances)
expense_balances <- data.frame(Repo = pos("Repos"),
                               Wholesale = pos("Trading liabilities") + pos("Other borrowed money"),
                               Sub_debt = pos("Subordinated debt"),
                               Deposits = pos("Interest-bearing domestic deposits") +
                                 pos("Interest-bearing foreign deposits"))
cashflows <- cbind(income, expense)
balances <- cbind(income_balances, expense_balances)
stopifnot(all(as.matrix(balances) > 0), max(abs(rowSums(income) - bank$II)) < 1e-10,
          max(abs(rowSums(expense) - bank$IE)) < 1e-10)
risk <- cbind(Short = short, Term = term, Credit = credit_spread, Volatility = vol)
predictors <- list(Reverse_repo = "Short", Cash = "Short", Trading_assets = c("Short", "Volatility"),
                   Other_income = c("Short", "Term"), Repo = "Short",
                   Wholesale = c("Short", "Credit", "Volatility"), Sub_debt = character(),
                   Deposits = "Short")

interest <- function(o, path, estimate = TRUE) {
  rows <- seq.int(o - 31L, o)
  by_line <- lapply(names(cashflows), function(k) {
    terms <- predictors[[k]]
    if (!length(terms)) return(rep(cashflows[[k]][o], nrow(path)))
    if (!estimate) {
      # Full pass-through for cash and repo. One quarter of the rate move
      # for longer exposures is an explicit scenario sensitivity only.
      beta <- if (k %in% c("Reverse_repo", "Cash", "Repo")) 1 else .25
      return(cashflows[[k]][o] + beta * (path[, "Short"] - short[o]) * balances[[k]][o] / 400)
    }
    annual <- 400 * cashflows[[k]] / balances[[k]]
    data <- cbind(Lag = lag1(annual)[rows], risk[rows, terms, drop = FALSE])
    fit <- net_ridge(data, annual[rows], lambda = .10)
    # Cap the persistence and constrain short-rate yield responses. A
    # capped short slope is a conservative sensitivity, not a causal beta.
    fit[2L] <- max(0, min(.95, fit[2L]))
    fit[3L] <- max(0, min(1, fit[3L]))
    old <- 0
    shift <- sweep(path[, terms, drop = FALSE], 2L, risk[o, terms], "-")
    vapply(seq_len(nrow(path)), function(h) {
      old <<- fit[2L] * old + sum(fit[-c(1L,2L)] * shift[h, ])
      (annual[o] + old) * balances[[k]][o] / 400
    }, 0.0)
  })
  names(by_line) <- names(cashflows)
  bucket <- as.data.frame(by_line)
  list(II = rowSums(bucket[names(income)]), IE = rowSums(bucket[names(expense)]), Buckets = bucket)
}
samples <- function(o) {
  future <- o + 1:9
  base <- precompute(o, date[future], origin_controls = quarterly_controls(o))
  base_f <- base$Forecast
  conditions <- cbind(Short = base$Rate, Term = term[o], Credit = credit_spread[o], Volatility = vol[o])
  projection <- interest(o, conditions)
  baseline_net <- base_f$II - base_f$IE
  structural_net <- projection$II - projection$IE
  midpoint <- (projection$II + projection$IE) / 2
  average_midpoint <- .5 * midpoint + .25 * (base_f$II + base_f$IE)
  record <- function(model, ii, ie) {
    net <- ii - ie
    exp <- base_f$NIE + .25 * base$Compensation_share * (net - baseline_net)
    data.frame(Model = model, Origin = q[o], Lead = 1:9, Target = q[future],
               Forecast_II = ii, Actual_II = bank$II[future],
               Forecast_IE = ie, Actual_IE = bank$IE[future],
               Forecast_NII = net, Actual_NII = bank$II[future] - bank$IE[future],
               Forecast_PPNR = net + base_f$NIR - exp, Actual_PPNR = train$PPNR[future] / 1e6)
  }
  controlled <- function(name, center, net) record(name, center + net / 2, center - net / 2)
  rbind(record("Repeat gross interest", bank$II[o], bank$IE[o]),
        record("Aggregate gross, damped margin", base_f$II, base_f$IE),
        record("Bucketed gross lines", projection$II, projection$IE),
        controlled("Bucketed gross, damped margin", midpoint, baseline_net),
        controlled("Average gross midpoint, damped margin", average_midpoint, baseline_net),
        controlled("Bucketed gross, 25% structural net", midpoint, .75 * baseline_net + .25 * structural_net))
}
f <- do.call(rbind, lapply(34:53, samples))
stopifnot(max(f$Target) == "2024 Q2", all(is.finite(as.matrix(f[5:12]))))
stats <- function(z, scope) do.call(rbind, lapply(split(z, z$Model), function(r) {
  do.call(rbind, lapply(c("II", "IE", "NII", "PPNR"), function(k) {
    a <- r[[paste0("Actual_", k)]]
    err <- r[[paste0("Forecast_", k)]] - a
    data.frame(Scope = scope, Model = r$Model[1L], Series = k, Cells = nrow(r),
               MAPE = 100 * mean(abs(err[a != 0] / a[a != 0])), MAE = mean(abs(err)), Bias = mean(err))
  }))
}))
s <- rbind(stats(f, "All 20"), stats(subset(f, Lead >= 7L), "All 20 Q7–9"),
           stats(subset(f, Origin >= "2020 Q3"), "Later seven"),
           stats(subset(f, Origin >= "2020 Q3" & Lead >= 7L), "Later seven Q7–9"))
o <- 62L
base <- precompute(o, seq(as.Date("2024-10-01"), by = "quarter", length.out = 9L)-1L)
risk_projection <- cbind(Short = base$Rate, Term = term[o], Credit = credit_spread[o], Volatility = vol[o])
sensitivity <- do.call(rbind, lapply(c(TRUE,FALSE), function(estimate) {
  default <- interest(o, risk_projection, estimate)
  up <- risk_projection
  up[, "Short"] <- up[, "Short"] + 1
  shock <- interest(o, up, estimate)
  d <- colSums(shock$Buckets - default$Buckets)
  from <- rep(c("II", "IE"), c(ncol(income), ncol(expense)))
  data.frame(Method = if (estimate) "Estimated bucket slopes" else "Illustrative pass-through",
             Side = from, Bucket = names(d), Nine_quarter_USD_bn = unname(d))
}))
write.csv(f, file.path(out, "interest_bucket_forecasts.csv"), row.names = FALSE)
write.csv(s, file.path(out, "interest_bucket_scores.csv"), row.names = FALSE)
write.csv(sensitivity, file.path(out, "interest_bucket_sensitivity.csv"), row.names = FALSE)
print(subset(s, Scope == "All 20"), digits = 5, row.names = FALSE)
print(sensitivity, digits = 4, row.names = FALSE)

# Run from the project root after Run_PPNR_presentation_candidates.R.
# The shared funding code is loaded in a private environment and writes no files.
fund <- new.env()
fund$repricing_read_only <- TRUE
sys.source("Run_PPNR_funding_repricing.R", envir = fund)
outdir <- file.path("results", "ppnr_vintage_rates_noninterest")
h <- fund$horizon
y <- fund$series
q <- fund$quarters
n <- fund$n
macro <- fund$inputs$Macroeconomic
macro_columns <- setdiff(names(macro), c("Date", "Scenario Name"))
vintages <- read.csv("data_splits/spf_training/spf_treasury_vintages.csv")
vintages$Origin <- with(vintages, paste(Year, paste0("Q", Quarter)))
stopifnot(!anyDuplicated(vintages$Origin), identical(vintages$Origin, q[fund$origins]),
          all(as.Date(vintages$Released) <= fund$date[fund$origins]))

# The survey gives direct quarterly estimates for horizons 1–4. For 5–9,
# use the median annual forecast for the target calendar year from that
# same release. It is an annual-level extension, rather than another survey.
survey_path <- function(o, series) {
  pick <- vintages[vintages$Origin == q[o], ]
  year_offset <- as.integer(format(fund$date[o + seq_len(h)], "%Y")) - pick$Year
  long <- paste0(series, LETTERS[1L + year_offset[5:h]])
  keys <- c(paste0(series, 3:6), long)
  unlist(pick[keys], use.names = FALSE)
}
future_macro <- function(o, method) {
  if (method %in% fund$methods) return(fund$macro_path(o, method))
  p <- fund$observed[rep(o, h), ]
  p$Short <- survey_path(o, "TBILL")
  if (method == "SPF quarterly + anchored tail") {
    old <- fund$observed$Short[seq.int(o - fund$window + 1L, o)]
    fit_count <<- fit_count + 1L
    b <- stats::lm.fit(cbind(1, head(old, -1L)), tail(old, -1L))$coefficients
    phi <- max(0, min(.85, b[2L]))
    anchor <- mean(tail(old, 8L))
    p$Short[5:h] <- pmax(0, anchor + phi^seq_len(h - 4L) * (p$Short[4L] - anchor))
  }
  if (method == "SPF short and long") {
    p$Term <- survey_path(o, "TBOND") - p$Short
  }
  # In short-only tests, long yields move in parallel with the short rate.
  # For both SPF paths, the observed credit spread and VIX stay fixed.
  p
}

# The group inside the fee line is labeled as reported on the Y-9C. The form
# does not isolate this firm's AUM fee stream or the costs of specific activities.
trade <- fund$quarterly("BHCKA220")
fees <- fund$quarterly("BHCKC888") + fund$quarterly("BHCKC886")
comp <- fund$quarterly("BHCK4135")
rest_income <- y$NIR - trade - fees
other_cost <- y$NIE - comp
stopifnot(all(is.finite(c(trade, fees, comp))), all(fees > 0), all(other_cost > 0))
trail4 <- function(x) as.numeric(stats::filter(x, rep(.25, 4L), sides = 1))
eq_index <- "Dow Jones Total Stock Market Index (Level)"
vix <- "Market Volatility Index (Level)"
eq_return <- fund$change(log(macro[[eq_index]]))
log_vix <- log(macro[[vix]])
vix_anchor <- trail4(log_vix)
trade_base <- trail4(trade)
fit_count <- 0L
noninterest_fits <- 0L
noninterest_fit <- function(o) {
  rows <- seq.int(o - fund$window + 1L, o)
  slope <- function(response, predictors) {
    noninterest_fits <<- noninterest_fits + 1L
    valid <- rows[complete.cases(response[rows], predictors[rows, , drop = FALSE])]
    stopifnot(length(valid) >= 30L)
    f <- stats::lm.fit(cbind(1, predictors[valid, , drop = FALSE]), response[valid])
    stopifnot(all(is.finite(f$coefficients)))
    unname(f$coefficients[-1L])
  }
  trade_beta <- slope(trade - fund$lag1(trade_base),
                      cbind(eq_return, log_vix - fund$lag1(vix_anchor)))
  fee_elasticity <- slope(fund$change(log(fees)), cbind(eq_return))
  comp_beta <- slope(fund$change(comp), cbind(fund$change(y$NIR)))
  list(Trading = trade_beta, Fee = max(0, min(1, fee_elasticity)),
       Compensation = max(0, min(1, comp_beta)))
}
noninterest_path <- function(o, f, market) {
  index <- c(macro[[eq_index]][o], market[[eq_index]])
  equities <- diff(log(index))
  volatility <- log(market[[vix]]) - vix_anchor[o]
  base <- seq.int(o - 3L, o)
  trading <- trade_base[o] + f$Trading[1L] * equities + f$Trading[2L] * volatility
  fee <- mean(fees[base]) * (market[[eq_index]] / index[1L])^f$Fee
  other_revenue <- rep(mean(rest_income[base]), nrow(market))
  income <- trading + fee + other_revenue
  compensation <- mean(comp[base]) + f$Compensation * (income - mean(y$NIR[base]))
  other_expense <- rep(mean(other_cost[base]), nrow(market))
  data.frame(NIR = income, NIE = compensation + other_expense, Trading = trading, Fees = fee,
             Other_Revenue = other_revenue, Compensation = compensation, Other_Cost = other_expense)
}

issue <- list()
rate_predictions <- list()
block_predictions <- list()
ni_details <- list()
for (o in fund$origins) {
  f <- fund$estimate_at_origin(o)
  g <- noninterest_fit(o)
  issue[[length(issue) + 1L]] <- data.frame(Origin = q[o], Trading_Equity = g$Trading[1L],
    Trading_VIX = g$Trading[2L], Fee_Elasticity = g$Fee, Compensation_Slope = g$Compensation)
  target <- o + seq_len(h)
  id <- data.frame(Origin = q[o], Target = q[target], Horizon = seq_len(h))
  prior <- fund$predictions[fund$predictions$Origin == q[o] &
    fund$predictions$Macro_Method == "Anchored" &
    fund$predictions$Model == "Rate-responsive NII + half noninterest", ]
  stopifnot(identical(prior$Target, q[target]))
  for (method in c("Flat", "Anchored", "SPF short only", "SPF short and long", "SPF quarterly + anchored tail")) {
    p <- future_macro(o, method)
    hfund <- fund$funding_paths(o, f, p)
    rate_predictions[[length(rate_predictions) + 1L]] <- data.frame(id,
      Method = method, Released = if (grepl("^SPF", method))
        vintages$Released[match(q[o], vintages$Origin)] else NA_character_,
      SPF_Source = if (grepl("^SPF", method)) {
        tail_source <- if (method == "SPF quarterly + anchored tail") "Modeled tail" else "Annual"
        c(rep("Quarterly", 4L), rep(tail_source, h - 4L))
      } else NA_character_,
      Short = p$Short, Ten_Year = p$Short + p$Term,
      Actual_Short = fund$observed$Short[target], Actual_Ten_Year = with(fund$observed, (Short + Term)[target]),
      II = hfund$RateMarginNII + hfund$TotalMerged, IE = hfund$TotalMerged,
      NII = hfund$RateMarginNII, NIR = prior$Forecast_NIR, NIE = prior$Forecast_NIE,
      PPNR = hfund$RateMarginNII + prior$Forecast_NIR - prior$Forecast_NIE,
      Actual_IE = y$IE[target], Actual_NII = y$NII[target], Actual_PPNR = y$PPNR[target])
  }
  market_now <- macro[rep(o, h), ]
  anchored_nii <- prior$Forecast_NII
  benchmark_ppnr <- rep(y$PPNR[o], h)
  for (method in c("Projected market", "Realized market diagnostic")) {
    market <- if (method == "Projected market") market_now else macro[target, ]
    split <- noninterest_path(o, g, market)
    ni_details[[length(ni_details) + 1L]] <- data.frame(id, Method = method, split,
      Actual_Trading = trade[target], Actual_Fees = fees[target], Actual_Other_Revenue = rest_income[target],
      Actual_Compensation = comp[target], Actual_Other_Cost = other_cost[target])
    macro_method <- if (method == "Projected market") "Anchored" else "Realized macro diagnostic"
    old <- fund$find_prior(o, macro_method, "Direct NII AR")
    half_nir <- (old$Forecast_NIR + y$NIR[o]) / 2
    half_nie <- (old$Forecast_NIE + y$NIE[o]) / 2
    seasonal <- o - 3L + (seq_len(h) - 1L) %% 4L
    fixed <- function(x) rep(x, h)
    blocks <- list("Last observed components" = data.frame(NIR = fixed(y$NIR[o]), NIE = fixed(y$NIE[o])),
      "Trailing four mean" = data.frame(NIR = fixed(mean(y$NIR[(o-3L):o])), NIE = fixed(mean(y$NIE[(o-3L):o]))),
      "Seasonal naive" = y[seasonal, c("NIR", "NIE")],
      "Previous compact, half change" = data.frame(NIR = half_nir, NIE = half_nie),
      "Split income only" = data.frame(NIR = split$NIR, NIE = half_nie),
      "Split expense only" = data.frame(NIR = half_nir, NIE = split$NIE),
      "Split income and expense" = split[c("NIR", "NIE")])
    for (label in names(blocks)) {
      b <- blocks[[label]]
      block_predictions[[length(block_predictions) + 1L]] <- data.frame(id,
        Method = method, Model = label, b, PPNR = anchored_nii + b$NIR - b$NIE,
        Last_PPNR = benchmark_ppnr, Actual_PPNR = y$PPNR[target], Actual_NIR = y$NIR[target],
        Actual_NIE = y$NIE[target], Equity_Return = eq_return[target], VIX = macro[[vix]][target])
    }
  }
}
rates <- do.call(rbind, rate_predictions)
noninterest <- do.call(rbind, block_predictions)
anchor <- subset(rates, Method == "Anchored")
stopifnot(max(abs(anchor$PPNR - fund$predictions$Forecast_PPNR[
  fund$predictions$Model == "Rate-responsive NII + half noninterest" &
    fund$predictions$Macro_Method == "Anchored"])) < 1e-10)

metrics <- function(x, t) {
  err <- abs(x[[t]] - x[[paste0("Actual_", t)]])
  pct <- (err / abs(x[[paste0("Actual_", t)]])) * 100
  rate <- t %in% c("Short", "Ten_Year")
  data.frame(Target = t, Origins = length(unique(x$Origin)), Count = nrow(x), MAE = mean(err),
    MAPE = if (rate || t == "NII") NA_real_ else mean(pct))
}
score_rates <- function(x) do.call(rbind, lapply(c("Short", "Ten_Year", "IE", "NII", "PPNR"),
    function(t) metrics(x, t)))
rate_results <- list()
for (label in unique(rates$Method)) {
  d <- rates[rates$Method == label, ]
  for (scope in c("All", "H1–4", "H5–9", "H7–9")) {
    z <- switch(scope, All = d, "H1–4" = subset(d, Horizon <= 4L),
                "H5–9" = subset(d, Horizon >= 5L), "H7–9" = subset(d, Horizon >= 7L))
    rate_results[[length(rate_results) + 1L]] <- data.frame(Method = label, Scope = scope, score_rates(z))
  }
}
noninterest_results <- list()
for (d in split(noninterest, list(noninterest$Model, noninterest$Method), drop = TRUE)) {
  for (scope in c("All", "H7–9", "Early five", "Later seven", "Drawdown quarters", "2019 Q4 replay", "2022 Q1 replay")) {
    z <- switch(scope, All = d, "H7–9" = subset(d, Horizon >= 7L),
                "Early five" = subset(d, Origin %in% q[head(fund$origins, 5L)]),
                "Later seven" = subset(d, Origin %in% q[tail(fund$origins, 7L)]),
                "Drawdown quarters" = subset(d, VIX >= 35 | Equity_Return <= log(.9)),
                "2019 Q4 replay" = subset(d, Origin == "2019 Q4"),
                "2022 Q1 replay" = subset(d, Origin == "2022 Q1"))
    last <- z
    last$PPNR <- last$Last_PPNR
    b <- metrics(last, "PPNR")$MAPE
    results <- do.call(rbind, lapply(c("NIR", "NIE", "PPNR"), function(t) metrics(z, t)))
    noninterest_results[[length(noninterest_results) + 1L]] <- data.frame(
      Scope = scope, Method = d$Method[1L], Model = d$Model[1L], results,
      Last_PPNR_MAPE = b)
  }
}

# Feed exactly the two Fed paths through the same models, including the
# two-quarter flat bridge used in the earlier experiment.
scenario_files <- fund$scenario_files
scenario_fit <- noninterest_fit(n)
scenario_rows <- lapply(names(scenario_files), function(label) {
  macro_file <- read.csv(file.path(fund$fed_dir, scenario_files[[label]]), check.names = FALSE)
  m <- macro_file[match(fund$scenario_quarters, macro_file$Date), macro_columns, drop = FALSE]
  bridge <- macro[rep(n, 2L), macro_columns, drop = FALSE]
  split <- noninterest_path(n, scenario_fit, rbind(bridge, m))[-(1:2), ]
  old <- fund$stress[fund$stress$Scenario == label, ]
  stopifnot(identical(old$Quarter, fund$scenario_quarters))
  data.frame(Scenario = label, Quarter = old$Quarter, Net_Interest = old$RateMarginNII,
             old[c("Rate_Margin_II", "TotalMerged", "Half_NIR", "Half_NIE", "Rate_Margin_PPNR")],
             split, Split_PPNR = old$RateMarginNII + split$NIR - split$NIE)
})
scenario <- do.call(rbind, scenario_rows)
stopifnot(all(rates$Target %in% q), nrow(rates) == 20L * h * 5L,
          all(is.finite(rates$PPNR)), all(is.finite(noninterest$PPNR)),
          all(abs(rates$PPNR - (rates$II - rates$IE + rates$NIR - rates$NIE)) < 1e-10),
          all(abs(scenario$NIR - rowSums(scenario[c("Trading", "Fees", "Other_Revenue")])) < 1e-10),
          all(abs(scenario$NIE - scenario$Compensation - scenario$Other_Cost) < 1e-10))

# Pre-provision net revenue signs. A fall in expense offsets lost revenue.
pieces <- c("Net_Interest", "Half_NIR", "Half_NIE", "Trading", "Fees", "Other_Revenue",
            "Compensation", "Other_Cost")
baseline <- colSums(scenario[scenario$Scenario == "Fed baseline", pieces])
adverse <- colSums(scenario[scenario$Scenario == "Severely adverse", pieces])
direction <- c(1, 1, -1, 1, 1, 1, -1, -1)
attribution <- data.frame(Component = pieces, Baseline = unname(baseline),
                          Adverse = unname(adverse),
                          PPNR_Change = unname((adverse - baseline) * direction))
comparison <- function(column) {
  sum(scenario[[column]][scenario$Scenario == "Severely adverse"]) -
    sum(scenario[[column]][scenario$Scenario == "Fed baseline"])
}
stopifnot(abs(sum(attribution$PPNR_Change[1:3]) - comparison("Rate_Margin_PPNR")) < 1e-9,
          abs(sum(attribution$PPNR_Change[c(1, 4:8)]) - comparison("Split_PPNR")) < 1e-9)

if (!isTRUE(get0("vintage_read_only", inherits = FALSE))) {
  dir.create(outdir, showWarnings = FALSE, recursive = TRUE)
  save_table <- function(x, name) write.csv(x, file.path(outdir, paste0(name, ".csv")), row.names = FALSE)
  save_table(rates, "rate_path_predictions")
  save_table(do.call(rbind, rate_results), "rate_path_scores")
  save_table(noninterest, "noninterest_predictions")
  save_table(do.call(rbind, ni_details), "noninterest_component_predictions")
  save_table(do.call(rbind, noninterest_results), "noninterest_scores")
  save_table(do.call(rbind, issue), "noninterest_coefficients")
  save_table(scenario, "scenario_noninterest_paths")
  save_table(attribution, "scenario_attribution")
  save_table(data.frame(Trading_Equity = scenario_fit$Trading[1L], Trading_VIX = scenario_fit$Trading[2L],
    Fee_Elasticity = scenario_fit$Fee, Compensation_Slope = scenario_fit$Compensation), "scenario_noninterest_coefficients")
  save_table(data.frame(Training_End = q[n], Origins = length(fund$origins),
                        Repricing_Fits = fund$fit_count, Rate_Splice_Fits = fit_count,
                        Noninterest_Fits = noninterest_fits), "run_summary")
}

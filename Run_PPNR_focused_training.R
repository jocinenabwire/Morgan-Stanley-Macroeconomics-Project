# A bounded, training-only comparison of Morgan Stanley PPNR forecasts.
# Run from the project root: Rscript --vanilla Run_PPNR_focused_training.R
source("OLS_origin_predictors.R")

output_dir <- file.path("results", "ppnr_focused_training")
fit_cap <- 2000000L
fit_counts <- c(component_ols = 0L, rate_ar1 = 0L, direct_ppnr_ar1 = 0L)
counted_fit <- function(kind, x, y) {
  if (sum(fit_counts) >= fit_cap) stop("Estimation cap reached.")
  fit_counts[kind] <<- fit_counts[kind] + 1L
  stats::lm.fit(x, y)
}

window_size <- 32L
horizon <- 9L
train <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv", check.names = FALSE)
dates <- as.Date(train$Date)
year <- as.integer(format(dates, "%Y"))
quarter <- 1L + (as.integer(format(dates, "%m")) - 1L) %/% 3L
quarters <- paste(year, paste0("Q", quarter))
targets <- c("II", "IE", "NIR", "NIE")
outcomes <- setNames(train[c("Total interest income", "Total interest expense",
                             "Total noninterest income", "Total noninterest expense")], targets) / 1e6
combine_ppnr <- function(z) z[, "II"] - z[, "IE"] + z[, "NIR"] - z[, "NIE"]
ppnr <- combine_ppnr(outcomes)
stopifnot(nrow(train) == 62L, quarters[1L] == "2009 Q1", tail(quarters, 1L) == "2024 Q2",
          all(diff(4L * year + quarter) == 1L), max(abs(ppnr - train$PPNR / 1e6)) < 1e-10)
origins <- seq.int(match("2017 Q2", quarters), nrow(train) - horizon)
stopifnot(length(origins) == 20L, quarters[tail(origins, 1L)] == "2022 Q1")
origin_rows <- rep(origins, each = horizon)
horizons <- rep(seq_len(horizon), length(origins))
target_rows <- origin_rows + horizons
keys <- data.frame(Origin = quarters[origin_rows], Horizon = horizons,
                   Forecast_Quarter = quarters[target_rows])
# A small chronological check, calibrated only on complete nine-quarter paths.
calibration_origins <- head(origins, 5L)
freeze_origin <- max(calibration_origins) + horizon
later_origins <- origins[origins >= freeze_origin]
partitions <- list(All = seq_along(origin_rows),
                   Calibration = which(origin_rows %in% calibration_origins),
                   Later = which(origin_rows %in% later_origins))
stopifnot(length(later_origins) == 7L,
          max(target_rows[partitions$Calibration]) < min(target_rows[partitions$Later]))

sources <- read_ppnr_origin_sources(quarters)
macro <- sources$Macroeconomic
balance <- sources$Balance
levels <- list(
  rate3m = macro[["3-month Treasury rate"]],
  bbb = macro[["BBB corporate yield"]],
  vix = macro[["Market Volatility Index (Level)"]],
  stock = macro[["Dow Jones Total Stock Market Index (Level)"]],
  rgdp = macro[["Real GDP growth"]],
  repos = balance[["Repos"]] / 1e6,
  borrowed = balance[["Other borrowed money"]] / 1e6,
  deposits = (balance[["Interest-bearing domestic deposits"]] +
                 balance[["Interest-bearing foreign deposits"]]) / 1e6,
  loans = balance[["Loans held for investment"]] / 1e6,
  reverse_repos = balance[["Reverse repos"]] / 1e6,
  liquid = balance[["Interest-bearing balances US"]] / 1e6,
  trading_assets = balance[["Trading assets"]] / 1e6,
  assets = balance[["Total assets"]] / 1e6
)
stopifnot(all(vapply(levels, function(x) length(x) == length(quarters) && all(is.finite(x)), logical(1))))
rate_terms <- c("rate3m", "bbb")
rate_methods <- c("Flat rates", "Anchored AR(1)", "Damped recent trend")

# Compare modest, prespecified rate paths. Balance-sheet inputs stay flat in
# this experiment so the funding-rate path can be compared on equal terms.
project_levels <- function(origin, method) {
  bank_history <- lapply(levels, function(x) x[seq_len(origin)])
  project <- function(name) {
    x <- bank_history[[name]]
    previous <- tail(x, 1L)
    h <- seq_len(horizon)
    future <- rep(previous, horizon)
    if (name %in% rate_terms && method == "Anchored AR(1)") {
      w <- tail(x, window_size)
      fit <- counted_fit("rate_ar1", cbind(1, head(w, -1L)), tail(w, -1L))
      phi <- fit$coefficients[2L]
      if (!is.finite(phi)) phi <- 0
      phi <- max(0, min(.85, phi))
      anchor <- mean(tail(x, 8L))
      future <- anchor + phi^h * (previous - anchor)
    }
    if (name %in% rate_terms && method == "Damped recent trend") {
      slope <- (previous - tail(x, 5L)[1L]) / 4
      future <- pmax(0, previous + slope * cumsum(.7^(h-1L)))
    }
    c(tail(x, 2L), future)
  }
  setNames(lapply(names(bank_history), project), names(bank_history))
}

make_features <- function(z) {
  to_change <- function(x) ppnr_transform_predictor(x, "Difference")
  to_growth <- function(x) ppnr_transform_predictor(x, "LogGrowth")
  # Exposure proxies are balances multiplied by a rate, expressed as a
  # decimal. Their fitted coefficients absorb differences from actual pricing.
  funding <- z$repos + z$borrowed + z$deposits
  lending <- z$loans + z$reverse_repos + z$liquid
  data.frame(
    Rate_3M = z$rate3m, BBB = z$bbb,
    Interest_Bearing_Deposits = z$deposits, Funding_Balance = funding,
    Borrowing_Exposure = z$rate3m * z$borrowed / 100,
    Funding_Exposure = z$rate3m * funding / 100,
    Lending_Exposure = z$rate3m * lending / 100,
    Lending_Balance = lending, Liquid_Balance = z$liquid, Assets = z$assets,
    Change_3M = to_change(z$rate3m),
    Change_Funding_Exposure = to_change(z$rate3m * funding / 100),
    Change_Lending_Exposure = to_change(z$rate3m * lending / 100),
    Growth_Equities = to_growth(z$stock),
    VIX = z$vix, Change_VIX = to_change(z$vix), Real_GDP_Growth = z$rgdp,
    Change_Trading_Assets = to_change(z$trading_assets),
    Asset_Growth = to_growth(z$assets)
  )
}

# Small economically motivated families. "Lag" is the preceding model
# response, fed back as a forecast after the first horizon.
model <- function(id, target, response, terms, input_lag = 0L) {
  list(ID=id, Target=target, Response=response, Terms=terms, Input_Lag=input_lag)
}
models <- list(
  model("IE_AR_log", "IE", "LogLevel", "Lag"),
  model("IE_AR_level", "IE", "Level", "Lag"),
  model("IE_rate", "IE", "Level", c("Lag","Rate_3M")),
  model("IE_funding_exposure", "IE", "Level", c("Lag","Funding_Exposure")),
  model("IE_borrowing_exposure", "IE", "Level", c("Lag","Borrowing_Exposure")),
  model("IE_funding_and_rate", "IE", "Level", c("Lag","Rate_3M","Funding_Balance")),
  model("IE_funding_and_BBB", "IE", "Level", c("Lag","BBB","Funding_Exposure")),
  model("IE_rate_deposits", "IE", "LogLevel", c("Lag","Rate_3M","Interest_Bearing_Deposits")),
  model("IE_change_rate", "IE", "Difference", c("Lag","Change_3M")),
  model("IE_change_exposure", "IE", "Difference", c("Lag","Change_Funding_Exposure")),
  model("IE_funding_no_lag", "IE", "Level", "Funding_Exposure"),
  model("II_AR_log", "II", "LogLevel", "Lag"),
  model("II_AR_level", "II", "Level", "Lag"),
  model("II_rate_lagged", "II", "Level", c("Lag","Rate_3M"), 1L),
  model("II_lending_exposure", "II", "Level", c("Lag","Lending_Exposure")),
  model("II_lending_and_rate", "II", "Level", c("Lag","Rate_3M","Lending_Balance")),
  model("II_lending_and_rate_lagged", "II", "Level", c("Lag","Rate_3M","Lending_Balance"), 1L),
  model("II_liquid_and_rate", "II", "LogLevel", c("Lag","Rate_3M","Liquid_Balance")),
  model("II_change_rate", "II", "Difference", c("Lag","Change_3M")),
  model("II_change_exposure", "II", "Difference", c("Lag","Change_Lending_Exposure")),
  model("II_lending_no_lag", "II", "Level", "Lending_Exposure"),
  model("NIR_AR_level", "NIR", "Level", "Lag"),
  model("NIR_AR_log", "NIR", "LogLevel", "Lag"),
  model("NIR_equities", "NIR", "LogLevel", c("Lag","Growth_Equities")),
  model("NIR_volatility", "NIR", "LogLevel", c("Lag","VIX"), 1L),
  model("NIR_activity", "NIR", "Level", c("Lag","Real_GDP_Growth"), 1L),
  model("NIR_equities_and_GDP", "NIR", "LogLevel", c("Lag","Growth_Equities","Real_GDP_Growth"), 1L),
  model("NIR_equities_change", "NIR", "Difference", c("Lag","Growth_Equities")),
  model("NIR_volatility_change", "NIR", "Difference", c("Lag","Change_VIX"), 1L),
  model("NIE_AR_level", "NIE", "Level", "Lag"),
  model("NIE_AR_log", "NIE", "LogLevel", "Lag"),
  model("NIE_assets", "NIE", "LogLevel", c("Lag","Assets"), 1L),
  model("NIE_activity", "NIE", "Level", c("Lag","Real_GDP_Growth"), 1L),
  model("NIE_change_assets", "NIE", "Difference", c("Lag","Asset_Growth"), 1L),
  model("NIE_change_trading", "NIE", "Difference", c("Lag","Change_Trading_Assets"), 1L)
)
names(models) <- vapply(models, function(x) x$ID, character(1))
expected_max_fits <- length(origins) * (length(models) + length(rate_terms) + 1L)
stopifnot(expected_max_fits <= fit_cap)

lag_one <- function(x) c(NA_real_, head(x, -1L))
estimate <- function(spec, origin, observed_features) {
  y <- outcomes[[spec$Target]][seq_len(origin)]
  response <- switch(spec$Response, Level=y, LogLevel=log(y), Difference=c(NA_real_, diff(y)))
  x <- observed_features[setdiff(spec$Terms, "Lag")]
  if (spec$Input_Lag == 1L) x[] <- lapply(x, lag_one)
  if ("Lag" %in% spec$Terms) x$Lag <- lag_one(response)
  rows <- seq.int(origin-window_size+1L, origin)
  design <- cbind(Intercept=1, as.matrix(x[rows, spec$Terms, drop=FALSE]))
  fit <- counted_fit("component_ols", design, response[rows])
  # A model with an explosive own lag is ineligible for a recursive forecast.
  b <- fit$coefficients
  if (fit$rank < ncol(design) || any(!is.finite(b)) ||
      ("Lag" %in% names(b) && abs(b[["Lag"]]) >= 1)) return(NULL)
  list(Beta=b, Last_Response=tail(response, 1L), Last_Level=tail(y, 1L))
}
predict_component <- function(spec, fit, projected_features) {
  if (is.null(fit)) return(rep(NA_real_, horizon))
  future <- projected_features[2L + seq_len(horizon) - spec$Input_Lag, , drop=FALSE]
  previous_response <- fit$Last_Response
  previous_level <- fit$Last_Level
  estimate <- numeric(horizon)
  for (h in seq_len(horizon)) {
    terms <- setdiff(spec$Terms, "Lag")
    row <- c(Intercept=1, unlist(future[h, terms, drop=FALSE], use.names=TRUE))
    if ("Lag" %in% spec$Terms) row["Lag"] <- previous_response
    mu <- sum(row[names(fit$Beta)] * fit$Beta)
    estimate[h] <- switch(spec$Response, Level=mu, LogLevel=exp(mu), Difference=previous_level + mu)
    previous_level <- estimate[h]
    previous_response <- mu
  }
  # All four gross components must remain positive. Do not clip the model's
  # prediction or discard only the difficult forecast cells.
  if (any(!is.finite(estimate)) || any(estimate <= 0)) return(rep(NA_real_, horizon))
  estimate
}
component_seasonal <- function(y, origin) rep(y[(origin-3L):origin], length.out=horizon)
benchmark_x <- as.matrix(outcomes[origin_rows, ])
seasonal_x <- do.call(rbind, lapply(origins, function(o) {
  sapply(outcomes, component_seasonal, origin=o)
}))
actual_x <- as.matrix(outcomes[target_rows, ])
actual_ppnr <- ppnr[target_rows]
benchmark <- combine_ppnr(benchmark_x)
seasonal <- combine_ppnr(seasonal_x)
rate_records <- list()
forecast_sets <- setNames(lapply(rate_methods, function(method) {
  matrix(NA_real_, length(origin_rows), length(models), dimnames=list(NULL,names(models)))
}), rate_methods)

for (o in origins) {
  observed <- make_features(lapply(levels, function(x) x[seq_len(o)]))
  fits <- lapply(models, function(spec) estimate(spec, o, observed))
  cell <- which(origin_rows == o)
  for (method in rate_methods) {
    raw <- project_levels(o, method)
    projected <- make_features(raw)
    for (id in names(models)) {
      forecast_sets[[method]][cell,id] <- predict_component(models[[id]], fits[[id]], projected)
    }
    for (rate in rate_terms) {
      rate_records[[length(rate_records)+1L]] <- data.frame(
        Rate=rate, Path=method, keys[cell, ], Forecast=raw[[rate]][-(1:2)],
        Actual=levels[[rate]][target_rows[cell]])
    }
  }
}

direct_ar1 <- unlist(lapply(origins, function(o) {
  w <- ppnr[(o-window_size+1L):o]
  fit <- counted_fit("direct_ppnr_ar1", cbind(1, head(w,-1L)), tail(w,-1L))
  x <- numeric(horizon)
  previous <- ppnr[o]
  for (h in seq_len(horizon)) {
    previous <- fit$coefficients[1L] + fit$coefficients[2L] * previous
    x[h] <- previous
  }
  x
}), use.names=FALSE)
stopifnot(sum(fit_counts) == expected_max_fits)

metrics <- function(actual, forecast) {
  if (any(!is.finite(forecast))) return(c(MAPE=NA_real_, MAE=NA_real_))
  c(MAPE=mean(100 * abs(forecast-actual)/abs(actual)), MAE=mean(abs(forecast-actual)))
}
actual_for <- cbind(actual_x, PPNR=actual_ppnr)
component_scores <- list()
lookup <- function(method, target, id) {
  if (id == "Last") return(benchmark_x[,target])
  if (id == "Seasonal") return(seasonal_x[,target])
  forecast_sets[[method]][,id]
}
for (method in rate_methods) for (target in targets) {
  ids <- c("Last", "Seasonal", names(Filter(function(spec) spec$Target == target, models)))
  for (id in ids) {
    f <- lookup(method,target,id)
    for (scope in names(partitions)) {
      j <- partitions[[scope]]
      result <- metrics(actual_x[j,target], f[j])
      component_scores[[length(component_scores)+1L]] <- data.frame(
        Target=target, Method=method, Model=id, Scope=scope, MAPE=unname(result["MAPE"]),
        MAE_USD_bn=unname(result["MAE"]), Valid_Origins=sum(tapply(is.finite(f[j]),origin_rows[j],all)))
    }
  }
}
component_scores <- do.call(rbind, component_scores)

# A compact assembly rule for each common rate path: take the two best
# eligible regressions by component MAE, plus last observed and seasonal.
# Choose on PPNR MAPE with a component guard, then repeat from calibration
# scores only. The primary result may be the benchmark if regressions lose.
rank_assemblies <- function(scope) {
  j <- partitions[[scope]]
  scored <- subset(component_scores, Scope == scope & is.finite(MAE_USD_bn))
  baseline_mae <- colMeans(abs(benchmark_x[j, ] - actual_x[j, ]))
  list_of_scores <- list()
  for (method in rate_methods) {
    shortlist <- setNames(lapply(targets, function(target) {
      d <- scored[scored$Method==method & scored$Target==target &
                    !scored$Model %in% c("Last","Seasonal"), ]
      c("Last","Seasonal",head(d$Model[order(d$MAE_USD_bn,d$MAPE,d$Model)],2L))
    }),targets)
    mixtures <- expand.grid(shortlist, stringsAsFactors=FALSE)
    for (i in seq_len(nrow(mixtures))) {
      ids <- unlist(mixtures[i,targets], use.names=FALSE)
      paths <- setNames(lapply(seq_along(targets), function(k) lookup(method,targets[k],ids[k])),targets)
      paths <- as.matrix(as.data.frame(paths))
      component_mae <- colMeans(abs(paths[j,] - actual_x[j,]))
      err <- metrics(actual_ppnr[j], combine_ppnr(paths)[j])
      list_of_scores[[length(list_of_scores)+1L]] <- data.frame(
        Method=method, mixtures[i,targets], Selection_Scope=scope,
        Regressions=sum(!ids %in% c("Last","Seasonal")), MAPE=unname(err["MAPE"]),
        MAE_USD_bn=unname(err["MAE"]), Max_Component_MAE_Ratio=max(component_mae / baseline_mae),
        Gross_Component_MAE_USD_bn=sum(component_mae),
        Component_Guard=all(component_mae <= 1.10 * baseline_mae))
    }
  }
  d <- do.call(rbind,list_of_scores)
  d[order(!d$Component_Guard,d$MAPE,d$MAE_USD_bn,d$Regressions),]
}
full_rank <- rank_assemblies("All")
calibration_rank <- rank_assemblies("Calibration")
select_candidate <- function(d) {
  i <- which(d$Regressions>0 & d$Component_Guard)
  if (!length(i)) stop("No experimental assembly passes the component guard.")
  d[i[1L], , drop=FALSE]
}
best_full <- select_candidate(full_rank)
frozen <- select_candidate(calibration_rank)
path_for <- function(row) {
  setNames(as.data.frame(lapply(targets, function(target) {
    lookup(row$Method, target, row[[target]])
  })),targets)
}

selected_old <- read.csv("results/selected_ols_training_timing_v2/rolling_forecasts.csv")
old_path <- function(method) {
  d <- selected_old[selected_old$Predictor_Path==method, ]
  stopifnot(identical(d$Origin,keys$Origin),identical(d$Horizon,keys$Horizon))
  setNames(d[paste0("OLS_",targets)] / 1e6,targets)
}
comparisons <- list(
  "Last observed PPNR"=benchmark_x, "Seasonal PPNR"=seasonal_x,
  "Old selected OLS (AR1 inputs)"=old_path("AR1"),
  "Old selected OLS (flat inputs)"=old_path("LastValue"),
  "Best guarded mix (all origins)"=path_for(best_full),
  "Frozen mix (early origins)"=path_for(frozen)
)
comparison_scores <- list()
for (name in c(names(comparisons),"Direct PPNR AR(1)")) for (scope in names(partitions)) {
  paths <- comparisons[[name]]
  pred <- if (is.null(paths)) direct_ar1 else combine_ppnr(paths)
  j <- partitions[[scope]]
  for (target in if (is.null(paths)) "PPNR" else c(targets,"PPNR")) {
    z <- if (target=="PPNR") pred else paths[,target]
    comparison_scores[[length(comparison_scores)+1L]] <- data.frame(
      Model=name, Scope=scope, Target=target, Cells=length(j),
      MAPE=unname(metrics(actual_for[j,target], z[j])["MAPE"]),
      MAE_USD_bn=unname(metrics(actual_for[j,target], z[j])["MAE"]),
      H9_MAPE=unname(metrics(actual_for[j[horizons[j]==9],target],z[j[horizons[j]==9]])["MAPE"]))
  }
}
comparison_scores <- do.call(rbind,comparison_scores)
rate_records <- do.call(rbind,rate_records)
rate_records$Error <- abs(rate_records$Forecast-rate_records$Actual)
rate_scores <- aggregate(Error ~ Rate + Path + Horizon, rate_records, mean)
names(rate_scores)[4L] <- "MAE_percentage_points"

if (!isTRUE(get0("focused_read_only", inherits = FALSE))) {
  dir.create(output_dir, recursive=TRUE, showWarnings=FALSE)
  write_result <- function(data, filename) write.csv(data, file.path(output_dir, filename), row.names=FALSE)
  manifest <- do.call(rbind, lapply(models, function(x) {
    data.frame(Model=x$ID, Target=x$Target, Response=x$Response,
               Predictors=paste(x$Terms,collapse=" + "), Predictor_Lag=x$Input_Lag)
  }))
  write_result(manifest,"candidate_formulas.csv")
  write_result(component_scores,"component_scores.csv")
  write_result(rate_scores,"rate_path_scores.csv")
  write_result(rate_records,"rate_forecasts.csv")
  write_result(rbind(best_full,frozen),"selected_assemblies.csv")
  write_result(rbind(full_rank,calibration_rank),"assembly_scores.csv")
  write_result(comparison_scores,"comparison_scores.csv")
  write_result(data.frame(Fit_Type=names(fit_counts),Fits=unname(fit_counts)), "estimation_counts.csv")

  forecast_comparison <- do.call(rbind, lapply(names(comparisons), function(name) {
    z <- comparisons[[name]]
    data.frame(Model=name, keys, Actual_PPNR=actual_ppnr,
               as.data.frame(setNames(as.data.frame(z), paste0("Forecast_",targets))),
               Forecast_PPNR=combine_ppnr(z))
  }))
  write_result(forecast_comparison,"comparison_forecasts.csv")
  by_horizon <- do.call(rbind, lapply(c(names(comparisons), "Direct PPNR AR(1)"), function(name) {
    z <- comparisons[[name]]
    pred <- if (is.null(z)) direct_ar1 else combine_ppnr(z)
    do.call(rbind, lapply(names(partitions), function(scope) {
      do.call(rbind, lapply(seq_len(horizon), function(h) {
        j <- partitions[[scope]][horizons[partitions[[scope]]] == h]
        score <- metrics(actual_ppnr[j], pred[j])
        data.frame(Model=name, Scope=scope, Horizon=h, Origins=length(j),
                   MAPE=unname(score["MAPE"]), MAE_USD_bn=unname(score["MAE"]))
      }))
    }))
  }))
  write_result(by_horizon,"ppnr_scores_by_horizon.csv")
  candidate_forecasts <- do.call(rbind, lapply(rate_methods, function(method) {
    do.call(rbind, lapply(names(models), function(id) {
      data.frame(Method=method, Model=id, Target=models[[id]]$Target, keys,
                 Actual=actual_x[,models[[id]]$Target], Forecast=forecast_sets[[method]][,id])
    }))
  }))
  write_result(candidate_forecasts,"candidate_forecasts.csv")
  print(subset(comparison_scores,Target=="PPNR"),row.names=FALSE)
  print(rbind(best_full,frozen),row.names=FALSE)
  cat("Estimation runs:",sum(fit_counts),"of",fit_cap,"\n")
  cat("Calibration origins:",quarters[min(calibration_origins)],"through",
      quarters[max(calibration_origins)],"completed by",quarters[freeze_origin],"\n")
  cat("Later origins:",quarters[min(later_origins)],"through",quarters[max(later_origins)],"\n")

}

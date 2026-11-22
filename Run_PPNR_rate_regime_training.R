# Select and compare pre-existing forecast specifications inside training.
# The realized federal funds rate labels evaluation quarters and does not
# enter any forecast. The holdout and rolling-holdout outputs are not read.
vintage <- new.env()
vintage$vintage_read_only <- TRUE
sys.source("Run_PPNR_vintage_rates_noninterest.R", envir = vintage)
focused <- new.env()
focused$focused_read_only <- TRUE
sys.source("Run_PPNR_focused_training.R", envir = focused)
previous <- new.env()
previous$presentation_read_only <- TRUE
sys.source("Run_PPNR_presentation_candidates.R", envir = previous)
source("Selected_OLS_forecaster.R")

fund <- vintage$fund
y <- fund$series
macro <- vintage$macro
balance <- fund$inputs$Balance
quarters <- fund$quarters
n <- fund$n
last_common <- n - 9L
common <- fund$origins
recent <- seq.int(n - 8L, n - 4L)
stopifnot(length(common) == 20L, max(common) == last_common, tail(quarters, 1L) == "2024 Q2",
          identical(quarters[recent], c("2022 Q2", "2022 Q3", "2022 Q4", "2023 Q1", "2023 Q2")))

# FRED monthly FEDFUNDS is already a monthly average. Take the mean of
# the three observations per calendar quarter and track both quarterly
# changes and the net rate move across each scored forecast path.
monthly <- read.csv(file.path("data_splits", "training_macro", "FEDFUNDS_2017_2024Q2_monthly.csv"))
date <- as.Date(monthly$observation_date)
q <- paste(format(date, "%Y"), paste0("Q", (as.integer(format(date, "%m")) - 1L) %/% 3L + 1L))
stopifnot(all(table(q) == 3L), !anyDuplicated(date), all(is.finite(monthly$FEDFUNDS)),
          max(date) == as.Date("2024-06-01"))
policy <- aggregate(monthly$FEDFUNDS, list(Quarter = q), mean)
names(policy)[2L] <- "Fed_Funds"
policy$Change_bp <- round(100 * fund$change(policy$Fed_Funds), 8L)
policy$Fast_Move <- ifelse(policy$Change_bp >= 50, "Hike",
                           ifelse(policy$Change_bp <= -50, "Cut", "Other"))
rate <- setNames(policy$Fed_Funds, policy$Quarter)
initiative <- match("2020 Q3", quarters)
late <- common[common >= initiative]
stopifnot(length(late) == 7L, all((rate[quarters[late + 9L]] - rate[quarters[late]]) >= 2))

pick <- function(out, steps) head(out[c("II", "IE", "NIR", "NIE")], steps)
make_ols <- selected_ols_forecaster(y[c("II", "IE", "NIR", "NIE")] * 1e6, macro, balance)
compact <- function(y, x, o, h) {
  dy <- fund$change(y)
  ix <- seq.int(o - fund$window + 1L, o)
  b <- lm.fit(cbind(1, x[ix], fund$lag1(dy)[ix]), dy[ix])$coefficients
  lag <- dy[o]
  change <- numeric(h)
  for (i in seq_len(h)) {
    lag <- b[1L] + b[3L] * lag
    change[i] <- lag
  }
  y[o] + cumsum(change) / 2
}
assemble_focused <- function(o, config, h) {
  hist <- lapply(focused$levels, function(x) x[seq_len(o)])
  observed <- focused$make_features(hist)
  future <- focused$make_features(focused$project_levels(o, config$Method))
  as.data.frame(setNames(lapply(c("II", "IE", "NIR", "NIE"), function(t) {
    id <- config[[t]]
    if (id == "Last") return(rep(y[[t]][o], h))
    if (id == "Seasonal") return(head(focused$component_seasonal(y[[t]], o), h))
    spec <- focused$models[[id]]
    f <- focused$estimate(spec, o, observed)
    head(focused$predict_component(spec, f, future), h)
  }), c("II", "IE", "NIR", "NIE")))
}
# Fixed legacy VAR from the documented specification. The transforms are
# estimated only on source observations through the current origin.
legacy <- function(o, h) {
  d <- y[seq_len(o), ]
  x <- fund$observed[seq_len(o), ]
  diff1 <- fund$change
  v <- data.frame(d_II = diff1(d$II), ddlog_IE = diff1(diff1(log(d$IE))),
    d_Term_Spread = diff1(x$Term), d_BBB_Spread = diff1(x$Spread),
    d_NIR = diff1(d$NIR), g_NIE = diff1(log(d$NIE)),
    d_Rate_10Y = diff1(x$Short + x$Term))
  m <- vars::VAR(tail(v[1:4], fund$window), p = 2L, type = "const")
  z <- vars::VAR(tail(v[5:7], fund$window), p = 3L, type = "const")
  a <- predict(m, n.ahead = h)$fcst
  b <- predict(z, n.ahead = h)$fcst
  data.frame(II = d$II[o] + cumsum(a$d_II[, 1L]),
    IE = exp(log(d$IE[o]) + cumsum(diff(log(tail(d$IE, 2L))) + cumsum(a$ddlog_IE[, 1L]))),
    NIR = d$NIR[o] + cumsum(b$d_NIR[, 1L]),
    NIE = exp(log(d$NIE[o]) + cumsum(b$g_NIE[, 1L])))
}
forecast_at <- function(o) {
  h <- min(9L, n - o)
  j <- o + seq_len(h)
  m <- macro[rep(o, h), ]
  fitted <- fund$estimate_at_origin(o)
  rates <- head(fund$macro_path(o, "Anchored"), h)
  funding <- fund$funding_paths(o, fitted, rates)
  current <- function(nir, nie) data.frame(
    II = funding$RateMarginNII + funding$TotalMerged, IE = funding$TotalMerged, NIR = nir, NIE = nie)
  cmp <- function(t, x) compact(y[[t]], x, o, h)
  compact_nir <- cmp("NIR", 100 * vintage$eq_return)
  compact_nie <- cmp("NIE", fund$change(macro[["Commercial Real Estate Price Index (Level)"]]))
  split <- vintage$noninterest_path(o, vintage$noninterest_fit(o), m)
  p <- previous$make_origin_macro(o)$Anchored
  classic <- previous$create_paths(o, p, lapply(previous$components, previous$estimate_component, o = o),
    previous$estimate_bank_funding(o))$Forecasts
  strategies <- list(
    "Repeat last PPNR" = pick(y[rep(o, h), ], h),
    "Anchored NII + trailing four" = current(mean(y$NIR[(o-3L):o]), mean(y$NIE[(o-3L):o])),
    "Anchored NII + compact half" = current(compact_nir, compact_nie),
    "Anchored NII + split" = current(split$NIR, split$NIE),
    "Direct NII AR + compact" = pick(classic[["Direct NII AR"]], h),
    "Direct NII macro + compact" = pick(classic[["Direct NII macro"]], h),
    "Focused mix frozen early" = assemble_focused(o, focused$frozen, h),
    "Focused mix selected on all 20" = assemble_focused(o, focused$best_full, h),
    "Corrected OLS AR1" = make_ols(o, "AR1", h) / 1e6,
    "Corrected OLS last value" = make_ols(o, "LastValue", h) / 1e6,
    "Legacy VAR" = legacy(o, h))
  actual <- y[j, c("II", "IE", "NIR", "NIE", "NII", "PPNR")]
  names(actual) <- paste0("Actual_", names(actual))
  do.call(rbind, lapply(names(strategies), function(label) {
    z <- strategies[[label]]
    z$NII <- with(z, II - IE)
    z$PPNR <- with(z, NII + NIR - NIE)
    names(z) <- paste0("Forecast_", names(z))
    data.frame(Model = label, Origin = quarters[o], Target = quarters[j],
               Lead = seq_len(h), Actual_Funds_Move_bp = 100 * unname(rate[quarters[j]] - rate[quarters[o]]),
               actual, z, row.names = NULL)
  }))
}
origins <- c(common, recent)
predictions <- do.call(rbind, lapply(origins, forecast_at))
stopifnot(all(predictions$Target <= tail(quarters, 1L)), all(predictions$Target > predictions$Origin),
          !anyDuplicated(predictions[c("Model", "Origin", "Lead")]))

# Verify overlapping primary paths against the older saved result. Both
# selected OLS and current trailing-four levels share the timing conventions.
overlap <- subset(predictions, Model == "Anchored NII + trailing four" & Origin %in% quarters[common])
reference <- subset(vintage$noninterest, Method == "Projected market" & Model == "Trailing four mean")
key <- function(x) paste(x$Origin, x$Target)
stopifnot(isTRUE(all.equal(overlap$Forecast_PPNR, reference$PPNR[match(key(overlap), key(reference))],
                         tolerance = 1e-10)))
ref_ols <- read.csv("results/selected_ols_training_timing_v2/rolling_forecasts.csv")
ref_ols <- subset(ref_ols, Predictor_Path == "AR1")
ref_ols$Target <- ref_ols$Forecast_Quarter
overlap_ols <- subset(predictions, Model == "Corrected OLS AR1" & Origin %in% quarters[common])
stopifnot(isTRUE(all.equal(overlap_ols$Forecast_PPNR, ref_ols$OLS_PPNR[match(key(overlap_ols), key(ref_ols))] / 1e6,
                         tolerance = 1e-10)))

late_mask <- predictions$Origin %in% quarters[late]
common_mask <- predictions$Origin %in% quarters[common]
recent_mask <- predictions$Origin %in% quarters[recent]
hike_target <- policy$Quarter[policy$Fast_Move == "Hike" & policy$Quarter >= "2022 Q2"]
cut_target <- policy$Quarter[policy$Fast_Move == "Cut" & policy$Quarter <= "2020 Q4"]
filters <- list(
  "All 20, H1–9" = common_mask,
  "Late seven, H1–9" = late_mask,
  "Late seven, H7–9" = late_mask & predictions$Lead >= 7L,
  "Late seven, H9" = late_mask & predictions$Lead == 9L,
  "Late seven, fast-hike outcomes" = late_mask & predictions$Target %in% hike_target,
  "Later hike-era origins, H1–4" = recent_mask & predictions$Lead <= 4L,
  "Fast-cut outcomes, common origins" = common_mask & predictions$Target %in% cut_target)
# Hike/cut target diagnostics give each calendar quarter equal weight,
# regardless of how often the rolling forecast paths cover it.
evaluate <- function(z, label, target) {
  a <- z[[paste0("Actual_", target)]]
  f <- z[[paste0("Forecast_", target)]]
  error <- abs(f - a)
  percent <- 100 * error / abs(a)
  mean_score <- function(x) {
    if (grepl("outcomes", label)) mean(tapply(x, z$Target, mean)) else mean(x)
  }
  data.frame(Scope = label, Model = z$Model[1L], Series = target, Origins = length(unique(z$Origin)),
    Cells = nrow(z), Target_Quarters = length(unique(z$Target)),
    MAE = mean_score(error), MAPE = if (any(a == 0)) NA_real_ else mean_score(percent),
    Valid = all(is.finite(f)))
}
targets <- c("II", "IE", "NIR", "NIE", "NII", "PPNR")
scores <- do.call(rbind, lapply(names(filters), function(label) {
  d <- predictions[filters[[label]], ]
  do.call(rbind, lapply(split(d, d$Model), function(z)
    do.call(rbind, lapply(targets, function(t) evaluate(z, label, t)))))
}))
rank_scope <- "Late seven, H1–9"
board <- subset(scores, Scope == rank_scope & Series == "PPNR")
baseline <- subset(scores, Scope == rank_scope & Model == "Repeat last PPNR")
guard <- c("II", "IE", "NIR", "NIE", "NII")
board$Max_Component_MAE_Ratio <- vapply(board$Model, function(label) {
  d <- subset(scores, Scope == rank_scope & Model == label)
  max(d$MAE[match(guard, d$Series)] / baseline$MAE[match(guard, baseline$Series)])
}, numeric(1))
# Preserve the prior 10% component MAE check and include net interest.
board$Passes_Component_Check <- board$Max_Component_MAE_Ratio <= 1.10
baseline_mape <- baseline$MAPE[baseline$Series == "PPNR"]
board$Beats_Last <- board$MAPE < baseline_mape
tail <- subset(scores, Scope == "Late seven, H7–9" & Series == "PPNR")
board$H7_9_MAPE <- tail$MAPE[match(board$Model, tail$Model)]
board$Beats_Last_H7_9 <- board$H7_9_MAPE < tail$MAPE[tail$Model == "Repeat last PPNR"]
board <- board[order(board$MAPE, board$MAE, na.last = TRUE), ]

out <- file.path("results", "ppnr_rate_regime_training")
dir.create(out, recursive = TRUE, showWarnings = FALSE)
write <- function(x, file) write.csv(x, file.path(out, paste0(file, ".csv")), row.names = FALSE)
write(policy, "quarterly_fed_funds")
write(predictions, "forecasts")
write(scores, "scores")
write(board, "late_origin_ranking")
write(data.frame(Origin = quarters[late], Final_Target = quarters[late+9L],
  Fed_Funds_Start = unname(rate[quarters[late]]), Fed_Funds_End = unname(rate[quarters[late+9L]])),
  "late_origin_rate_moves")
print(board[c("Model","MAPE","MAE","Max_Component_MAE_Ratio","Passes_Component_Check")], row.names = FALSE)

# Match revised-GDP and as-published GDP experiments, holding other inputs fixed.
out <- "research_training_20261122/followup"
root <- "."
vintage <- read.csv(file.path(out, "philadelphia_real_gdp_vintages.csv"))
quarter <- function(x) {
  d <- as.Date(x)
  paste(format(d, "%Y"), paste0("Q", (as.integer(format(d, "%m")) - 1L) %/% 3L + 1L))
}
train <- read.csv(file.path(root, "data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv"), check.names = FALSE)
q <- quarter(train$Date)
origins <- seq.int(34L, 53L)
stopifnot(length(q) == 62L, tail(q, 1L) == "2024 Q2",
          identical(sort(unique(vintage$Vintage)), q[origins]),
          all(vintage$Quarter < vintage$Vintage))
macro <- read.csv(file.path(root, "2025-Table_1A_Historic_Domestic.csv"),
                  nrows = 194L, check.names = FALSE)
macro <- macro[match(q, macro$Date), ]
credit <- read.csv(file.path(root, "data_splits/training_macro/cycle_indicators/NFCICREDIT.csv"))
credit_by_quarter <- with(credit, tapply(NFCICREDIT, quarter(observation_date), mean))
revision <- read.csv(file.path(root, "data_splits/training_macro/output_gap_indicators/GDPC1.csv"))
revision$Quarter <- quarter(revision$observation_date)
gaps <- read.csv(file.path(root, "results/ppnr_component_output_gaps_training/indicators.csv"), check.names = FALSE)
stopifnot(identical(macro$Date, q), identical(gaps$Quarter, q),
          max(revision$Quarter) == "2024 Q2", max(credit$observation_date) <= "2024-06-30")
controls <- data.frame(Credit = unname(credit_by_quarter[q]),
                       Vacancies = gaps[["Log vacancies per unemployed"]],
                       Wages = gaps[["Financial wage growth"]])
income <- train[["Total noninterest income"]] / 1e6
net_interest <- train[["Net interest income"]] / 1e6
company <- read.csv(file.path(root, "y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv"), nrows = length(q))
stopifnot(identical(quarter(company$ReportDate), q))
comp_ytd <- company$BHCK4135 / 1e6
comp <- ifelse(endsWith(q, "Q1"), comp_ytd, c(NA_real_, diff(comp_ytd)))
equity_return <- c(NA_real_, 100 * diff(log(macro[["Dow Jones Total Stock Market Index (Level)"]])))
previous <- read.csv("research_training_20261122/forecasts.csv")
operating <- read.csv(file.path(out, "operating_margin_forecasts.csv"))
stopifnot(max(previous$Target) == "2024 Q2", max(operating$Target) == "2024 Q2")
source(file.path(out, "gdp_revenue_model.R"))
orig_forecast <- function(o) {
  leads <- seq_len(horizon)
  targets <- o + leads
  origin <- q[o]
  source <- list("Revised GDP" = revision[revision$Quarter < origin, c("Quarter", "GDPC1")],
                 "As-published GDP" = vintage[vintage$Vintage == origin, c("Quarter", "Real_GDP")])
  stopifnot(identical(source[[1L]]$Quarter, source[[2L]]$Quarter),
            tail(source[[1L]]$Quarter, 1L) == q[o - 1L])
  cost_bridge <- function(s) {
    m <- "25% compensation and inflation costs"
    x <- subset(operating, Model == m & Origin == origin & Series == s)
    stopifnot(identical(x$Target, q[targets]))
    x$Forecast
  }
  # Hold each non-revenue path fixed to isolate the GDP-vintage effect.
  reference_income <- cost_bridge("NIR")
  delta_to_ppnr <- cost_bridge("PPNR") - reference_income
  history <- seq_len(o)
  shares <- comp[history] / (income[history] + net_interest[history])
  seasonal_share <- vapply(targets, function(t) {
    same <- tail(which(substr(q[history], 6L, 7L) == substr(q[t], 6L, 7L)), 4L)
    .7 * median(tail(shares, 12L)) + .3 * median(shares[same])
  }, 0.0)
  histories <- lapply(source, function(x) forecast_nir_from_gdp(
    income[history], equity_return[history], controls[history, ], q[history], x))
  rbind_list <- lapply(names(histories), function(v) {
    gp <- histories[[v]]
    pred <- gp$Forecasts
    do.call(rbind, lapply(names(pred), function(label) {
      latest <- unname(gp$Latest[label])
      data.frame(Origin = origin, Target = q[targets], Lead = leads, Vintage = v, Model = label,
                 Latest_GDP_driver = latest,
                 NIR_forecast = pred[[label]], NIR_actual = income[targets],
                 PPNR_forecast = pred[[label]] + delta_to_ppnr,
                 PPNR_with_compensation = pred[[label]] + delta_to_ppnr -
                   .25 * seasonal_share * (pred[[label]] - reference_income),
                 PPNR_actual = train$PPNR[targets] / 1e6)
    }))
  })
  combined <- do.call(rbind, rbind_list)
  for (pair in list(c("2% gap change", "Published projected 2% GDP gap"),
                    c("Hamilton", "Revenue + Hamilton"),
                    c("GDP gap average", "Hamilton / 2% GDP gap forecast average"))) {
    reconstructed <- subset(combined, Model == pair[1L] & Vintage == "Revised GDP")
    saved <- subset(previous, Model == pair[2L] & Series == "NIR" & Origin == origin)
    stopifnot(identical(reconstructed$Target, saved$Target))
    difference <- max(abs(reconstructed$NIR_forecast - saved$Forecast))
    if (difference >= 1e-7) stop(origin, " ", pair[1L], " differs by ", format(difference))
  }
  combined
}
f <- do.call(rbind, lapply(origins, orig_forecast))
stopifnot(nrow(f) == 20L * 9L * 6L, max(f$Target) == "2024 Q2")
sets <- list("All 20" = f, "Late seven" = subset(f, Origin >= "2020 Q3"),
             "All 20 Q7–9" = subset(f, Lead >= 7L),
             "Late seven Q7–9" = subset(f, Origin >= "2020 Q3" & Lead >= 7L))
scores <- do.call(rbind, lapply(names(sets), function(k) {
  z <- sets[[k]]
  do.call(rbind, lapply(split(z, list(z$Model, z$Vintage), drop = TRUE), function(d) {
    e_nir <- d$NIR_forecast - d$NIR_actual
    e_ppnr <- d$PPNR_forecast - d$PPNR_actual
    data.frame(Scope = k, Model = d$Model[1L], Vintage = d$Vintage[1L], N = nrow(d),
               NIR_MAPE = mean(abs(e_nir / d$NIR_actual)) * 100,
               NIR_MAE = mean(abs(e_nir)), PPNR_MAPE = mean(abs(e_ppnr / d$PPNR_actual)) * 100,
               PPNR_MAE = mean(abs(e_ppnr)),
               PPNR_MAPE_with_compensation = mean(abs(d$PPNR_with_compensation / d$PPNR_actual - 1)) * 100,
               PPNR_MAE_with_compensation = mean(abs(d$PPNR_with_compensation - d$PPNR_actual)))
  }))
}))
write.csv(f, file.path(out, "gdp_vintage_forecasts.csv"), row.names = FALSE)
write.csv(scores, file.path(out, "gdp_vintage_scores.csv"), row.names = FALSE)
print(scores, digits = 5, row.names = FALSE)

# Training-only: decompose the joint gross errors and test net-margin forecasts.
out <- "research_training_20261122/followup"
root <- "."
d <- read.csv(file.path(root, "data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv"), check.names = FALSE)
date <- as.Date(d$Date)
q <- paste(format(date, "%Y"), paste0("Q", (as.integer(format(date, "%m")) - 1L) %/% 3L + 1L))
stopifnot(length(date) == 62L, max(date) == as.Date("2024-06-30"))
m <- read.csv(file.path(root, "2025-Table_1A_Historic_Domestic.csv"), nrows = 194L, check.names = FALSE)
balance <- read.csv(file.path(root, "Morgan_Stanley_Balance_Sheet.csv"), nrows = 62L, check.names = FALSE)
m <- m[match(q, m$Date), ]
stopifnot(identical(m$Date, q), identical(balance$Date, q))
short <- m[["3-month Treasury rate"]]
long <- m[["10-year Treasury yield"]]
term <- long - short
assets <- balance[["Total assets"]] / 1e6
liabilities <- balance[["Total liabilities"]] / 1e6
ii <- d[["Total interest income"]] / 1e6
ie <- d[["Total interest expense"]] / 1e6
nir <- d[["Total noninterest income"]] / 1e6
nie <- d[["Total noninterest expense"]] / 1e6
actual <- data.frame(II = ii, IE = ie, NII = ii - ie, PPNR = d$PPNR / 1e6)
stopifnot(max(abs(actual$PPNR - (actual$NII + nir - nie))) < 1e-9)

spf <- read.csv(file.path(root, "data_splits/spf_training/spf_treasury_vintages.csv"))
spf$Origin <- with(spf, paste(Year, paste0("Q", Quarter)))
prior <- read.csv("research_training_20261122/forecasts.csv")
reference <- "Hamilton / 2% GDP gap forecast average"
stopifnot(max(prior$Target) == "2024 Q2")
origins <- seq.int(34L, 53L)
stopifnot(identical(spf$Origin, q[origins]), all(as.Date(spf$Released) <= date[origins]))
leads <- seq_len(9L)
fits <- 0L
source(file.path(out, "net_interest_model.R"))
ridge <- function(x, y) {
  fits <<- fits + 1L
  net_ridge(x, y)
}

all_paths <- lapply(origins, function(o) {
  targets <- o + leads
  history <- seq_len(o)
  origin <- q[o]
  selected <- spf[spf$Origin == origin, ]
  stopifnot(nrow(selected) == 1L)
  survey_path <- function(stem) {
    year_offset <- as.integer(format(date[targets], "%Y")) - selected$Year
    columns <- c(paste0(stem, 3:6), paste0(stem, LETTERS[1L + year_offset[5:9]]))
    p <- as.numeric(selected[1L, columns])
    stopifnot(all(is.finite(p)))
    p
  }
  anchored_short <- 2.5 + (short[o] - 2.5) * .85 ^ leads
  survey_short <- survey_path("TBILL")
  survey_term <- survey_path("TBOND") - survey_short
  paths <- list(
    "Anchored" = cbind(Short = anchored_short, Term = term[o]),
    "SPF short" = cbind(Short = survey_short, Term = term[o]),
    "SPF curve" = cbind(Short = survey_short, Term = survey_term),
    "Half SPF / anchored" = cbind(Short = (survey_short + anchored_short) / 2,
                                Term = (survey_term + term[o]) / 2)
  )
  old <- function(model, field) {
    z <- subset(prior, Origin == origin & Model == model & Series == field)
    stopifnot(identical(z$Target, q[targets]), identical(z$Lead, leads))
    z$Forecast
  }
  noninterest <- old(reference, "NIR") - old(reference, "NIE")
  record <- function(model, gross_income, gross_expense) {
    net <- gross_income - gross_expense
    data.frame(Model = model, Origin = origin, Target = q[targets], Lead = leads,
               Trailing_short_move = short[o] - short[o - 4L],
               Actual_II = ii[targets], Actual_IE = ie[targets], Actual_NII = actual$NII[targets],
               Actual_PPNR = actual$PPNR[targets], Forecast_II = gross_income, Forecast_IE = gross_expense,
               Forecast_NII = net, Forecast_PPNR = net + noninterest)
  }
  reconcile <- function(model, mid, net) record(model, mid + net / 2, mid - net / 2)
  common_history <- cbind(Short = short[history], Term = term[history])
  rows <- seq.int(o - 31L, o)
  ratio_income <- 400 * ii[history] / assets[history]
  ratio_expense <- 400 * ie[history] / liabilities[history]
  ratio_net <- 400 * actual$NII[history] / assets[history]

  result <- list(record("Repeat gross interest", ii[o], ie[o]))
  mean_net <- mean(tail(actual$NII[history], 4L))
  result[[2L]] <- reconcile("Net interest four-quarter average", (ii[o] + ie[o]) / 2, mean_net)
  growth_margin <- diff1(ratio_net)
  change_x <- cbind(Own = lag1(growth_margin), dShort = diff1(short[history]), dTerm = diff1(term[history]))
  change_fit <- ridge(change_x[rows, ], growth_margin[rows])
  project_change <- function(d_short, d_term) {
    change <- tail(growth_margin, 1L)
    vapply(leads, function(h) {
      change <<- change_fit[1L] + min(.9, max(-.9, change_fit[2L])) * change +
        change_fit[3L] * d_short[h] + change_fit[4L] * d_term[h]
      change
    }, 0.0)
  }
  flat_change <- project_change(rep(0, 9L), rep(0, 9L))
  flat_net <- actual$NII[o] + .25 * cumsum(flat_change) * assets[o] / 400
  result[[3L]] <- reconcile("Flat rates / 25% margin changes", (ii[o] + ie[o]) / 2, flat_net)
  for (path_name in names(paths)) {
    path <- paths[[path_name]]
    income <- project_interest_ratio(ratio_income, common_history, path, o, estimate = ridge) * assets[o] / 400
    expense <- project_interest_ratio(ratio_expense, common_history, path, o, estimate = ridge) * liabilities[o] / 400
    midpoint <- (income + expense) / 2
    result[[length(result) + 1L]] <- record(paste(path_name, "/ independent gross"), income, expense)
    result[[length(result) + 1L]] <- reconcile(paste(path_name, "/ repeat net"), midpoint, actual$NII[o])
    margin <- project_interest_ratio(ratio_net, common_history, path, o, estimate = ridge) * assets[o] / 400
    result[[length(result) + 1L]] <- reconcile(paste(path_name, "/ direct margin"), midpoint, margin)
    result[[length(result) + 1L]] <- reconcile(paste(path_name, "/ 25% direct margin"), midpoint,
                                              .75 * actual$NII[o] + .25 * margin)
    d_short <- diff(c(short[o], path[, "Short"]))
    d_term <- diff(c(term[o], path[, "Term"]))
    projected_change <- project_change(d_short, d_term)
    delta_margin <- actual$NII[o] + cumsum(projected_change) * assets[o] / 400
    result[[length(result) + 1L]] <- reconcile(paste(path_name, "/ 25% margin changes"), midpoint,
                                              .75 * actual$NII[o] + .25 * delta_margin)
  }
  do.call(rbind, result)
})
forecasts <- do.call(rbind, all_paths)
stopifnot(!anyDuplicated(forecasts[c("Origin", "Model", "Lead")]),
          max(forecasts$Target) == "2024 Q2", min(forecasts$Forecast_IE) > 0,
          max(abs(forecasts$Forecast_II - forecasts$Forecast_IE - forecasts$Forecast_NII)) < 1e-10)

groups <- list("All 20" = rep(TRUE, nrow(forecasts)),
               "All 20 Q7–9" = forecasts$Lead >= 7L,
               "Late seven" = forecasts$Origin >= "2020 Q3",
               "Late seven Q7–9" = forecasts$Origin >= "2020 Q3" & forecasts$Lead >= 7L,
               "Rising known at origin" = forecasts$Trailing_short_move >= .5,
               "Falling known at origin" = forecasts$Trailing_short_move <= -.5)
run_groups <- function(f) do.call(rbind, lapply(names(groups), function(group) {
  d <- forecasts[groups[[group]], ]
  do.call(rbind, lapply(split(d, d$Model), function(z) f(z, group)))
}))
scores <- run_groups(function(z, group) {
  do.call(rbind, lapply(c("II", "IE", "NII", "PPNR"), function(s) {
    a <- z[[paste0("Actual_", s)]]
    e <- z[[paste0("Forecast_", s)]] - a
    data.frame(Group = group, Model = z$Model[1L], Series = s, Origins = length(unique(z$Origin)),
               Cells = nrow(z), MAPE = mean(100 * abs(e[a != 0L] / a[a != 0L])),
               MAE = mean(abs(e)), Bias = mean(e))
  }))
})
offsets <- run_groups(function(z, group) {
  i <- z$Forecast_II - z$Actual_II
  e <- z$Forecast_IE - z$Actual_IE
  net <- mean((i - e) ^ 2)
  e2 <- mean(e ^ 2)
  i2 <- mean(i ^ 2)
  offset <- 2 * mean(i * e)
  stopifnot(abs(i2 + e2 - offset - net) < 1e-9)
  data.frame(Group = group, Model = z$Model[1L], Income_MSE = i2, Expense_MSE = e2,
             Twice_cross_product = offset, Net_MSE = net, Gross_error_correlation = cor(i, e))
})
write.csv(forecasts, file.path(out, "net_interest_forecasts.csv"), row.names = FALSE)
write.csv(scores, file.path(out, "net_interest_scores.csv"), row.names = FALSE)
write.csv(offsets, file.path(out, "gross_error_offsets.csv"), row.names = FALSE)
write.csv(data.frame(Fits = fits, Origins = length(origins), End = max(date), Holdout_Used = FALSE),
          file.path(out, "net_interest_run.csv"), row.names = FALSE)
z <- subset(scores, Group == "All 20" & Series %in% c("NII", "PPNR"))
print(z[order(z$Series, z$MAE), c("Model", "Series", "MAPE", "MAE", "Bias")], row.names = FALSE, digits = 4)

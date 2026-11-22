# Read the fixed training-source files and assemble an origin forecast.
out <- "research_training_20261122/followup"
root <- "."
source(file.path(out, "gdp_revenue_model.R"))
source(file.path(out, "net_interest_model.R"))
quarter <- function(x) {
  d <- as.Date(x)
  paste(format(d, "%Y"), paste0("Q", (as.integer(format(d, "%m")) - 1L) %/% 3L + 1L))
}
train <- read.csv(file.path(root, "data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv"), check.names = FALSE)
date <- as.Date(train$Date)
q <- quarter(date)
stopifnot(length(q) == 62L, tail(q, 1L) == "2024 Q2")
m <- read.csv(file.path(root, "2025-Table_1A_Historic_Domestic.csv"), nrows = 194L, check.names = FALSE)
m <- m[match(q, m$Date), ]
b <- read.csv(file.path(root, "Morgan_Stanley_Balance_Sheet.csv"), nrows = length(q), check.names = FALSE)
raw <- read.csv(file.path(root, "y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv"), nrows = length(q))
gaps <- read.csv(file.path(root, "results/ppnr_component_output_gaps_training/indicators.csv"), check.names = FALSE)
credit <- read.csv(file.path(root, "data_splits/training_macro/cycle_indicators/NFCICREDIT.csv"))
gdp <- read.csv(file.path(out, "philadelphia_real_gdp_vintages.csv"))
gdp_latest <- read.csv(file.path(out, "philadelphia_real_gdp_2024Q2.csv"))
gdp <- rbind(gdp, gdp_latest)
spf <- read.csv(file.path(root, "data_splits/spf_training/spf_treasury_vintages.csv"))
spf <- rbind(spf[names(read.csv(file.path(out, "spf_2024Q2.csv")))], read.csv(file.path(out, "spf_2024Q2.csv")))
spf$Origin <- with(spf, paste(Year, paste0("Q", Quarter)))
stopifnot(identical(m$Date, q), identical(b$Date, q), identical(gaps$Quarter, q),
          identical(quarter(raw$ReportDate), q), all(raw$RSSD_ID == 2162966L),
          all(gdp$Quarter < gdp$Vintage), all(as.Date(spf$Released) <= date[match(spf$Origin, q)]))
controls <- data.frame(Credit = unname(with(credit, tapply(NFCICREDIT, quarter(observation_date), mean))[q]),
                       Vacancies = gaps[["Log vacancies per unemployed"]],
                       Wages = gaps[["Financial wage growth"]])
amounts <- c(II = "Total interest income", IE = "Total interest expense",
             NIR = "Total noninterest income", NIE = "Total noninterest expense")
bank <- setNames(train[unname(amounts)] / 1e6, names(amounts))
comp_ytd <- raw$BHCK4135 / 1e6
comp <- ifelse(endsWith(q, "Q1"), comp_ytd, diff1(comp_ytd))
short <- m[["3-month Treasury rate"]]
term <- m[["10-year Treasury yield"]] - short
equity <- diff1(100 * log(m[["Dow Jones Total Stock Market Index (Level)"]]))
cre <- m[["Commercial Real Estate Price Index (Level)"]]
prices <- m[["CPI inflation rate"]]
assets <- b[["Total assets"]] / 1e6
liabilities <- b[["Total liabilities"]] / 1e6

precompute <- function(o, target_dates, window = 32L, short_path_shift = 0,
                       future_gdp_growth = NULL, cre_index_change = NULL,
                       nonnegative_gdp = FALSE, scenario = NULL, net_method = "Damped margin change",
                       origin_controls = NULL, future_term_path = NULL) {
  known <- seq_len(o)
  targets <- quarter(target_dates)
  rows <- tail(seq_len(o), window)
  steps <- length(target_dates)
  if (is.null(cre_index_change)) cre_index_change <- rep(0, steps)
  if (is.null(scenario)) {
    stopifnot(steps >= 4L && steps <= 12L)
    sp <- spf[spf$Origin == q[o], ]
    years <- as.integer(format(target_dates, "%Y")) - sp$Year
    years_after_quarterly <- years[seq_along(years) > 4L]
    extension <- if (length(years_after_quarterly)) paste0("TBILL", LETTERS[1L + years_after_quarterly]) else character()
    keys <- c(paste0("TBILL", 3:6), extension)
    rate <- pmax(0, as.numeric(sp[1L, keys]) + short_path_shift)
    term_path <- if (is.null(future_term_path)) rep(term[o], steps) else future_term_path
    equity_path <- rep(0, steps)
  } else {
    rate <- scenario$Short
    term_path <- scenario$Term
    equity_path <- scenario$Equity
    cre_index_change <- scenario$CRE
  }
  stopifnot(all(lengths(list(rate, cre_index_change, term_path, equity_path)) == steps),
            all(is.finite(c(rate, cre_index_change, term_path, equity_path))))
  forward <- cbind(Short = rate, Term = term_path)
  past <- cbind(Short = short[known], Term = term[known])
  net <- bank$II - bank$IE
  gross_ii <- project_interest_ratio(400 * bank$II[known] / assets[known], past, forward, o, window = window) * assets[o] / 400
  gross_ie <- project_interest_ratio(400 * bank$IE[known] / liabilities[known], past, forward, o, window = window) * liabilities[o] / 400
  n <- net[o] + .25 * cumsum(project_margin_change(400 * net[known] / assets[known],
                       short[known], term[known], rate, term_path, window = window)) * assets[o] / 400
  if (net_method == "Independent gross lines") n <- gross_ii - gross_ie
  if (net_method == "Direct margin level") {
    n <- project_interest_ratio(400 * net[known] / assets[known], past,
                                forward, o, window = window) * assets[o] / 400
  }
  stopifnot(net_method %in% c("Damped margin change", "Independent gross lines", "Direct margin level"))
  mid <- (gross_ii + gross_ie) / 2
  ii <- mid + n / 2
  ie <- mid - n / 2

  vintage <- gdp[gdp$Vintage == q[o], c("Quarter", "Real_GDP")]
  stopifnot(nrow(vintage) >= 120L, tail(vintage$Quarter, 1L) == q[o - 1L])
  if (is.null(origin_controls)) origin_controls <- controls[known, ]
  stopifnot(identical(names(origin_controls), names(controls)), nrow(origin_controls) == o)
  rev <- forecast_nir_from_gdp(bank$NIR[known], equity[known], origin_controls, q[known], vintage, window = window,
                               future_gdp_growth = future_gdp_growth, nonnegative_gdp = nonnegative_gdp,
                               future_equity_return = equity_path, control_shifts = scenario$Control_shifts)
  nir <- rev$Forecasts[["GDP gap average"]]

  delta <- diff1(bank$NIE[known])
  x <- cbind(1, lag1(delta)[rows], diff1(cre[known])[rows])
  beta <- lm.fit(x, delta[rows])$coefficients
  stopifnot(abs(beta[2L]) < .95)
  e <- tail(delta, 1L)
  compact <- bank$NIE[o] + cumsum(vapply(seq_len(steps), function(h) {
    e <<- beta[1L] + beta[2L] * e + beta[3L] * cre_index_change[h]
    e
  }, 0.0))

  pct <- comp[known] / (bank$NIR[known] + net[known])
  share <- vapply(targets, function(t) {
    recent <- tail(which(substr(q[known], 6L, 7L) == substr(t, 6L, 7L)), 4L)
    .7 * median(tail(pct, 12L)) + .3 * median(pct[recent])
  }, 0.0)
  x <- tail(prices[known], 32L)
  center <- mean(x)
  old <- head(x, -1L) - center
  recent <- tail(x, -1L) - center
  phi <- sum(old * recent) / max(sum(old ^ 2), 1e-8)
  cpi_path <- pmax(0, pmin(8, center + min(.92, max(-.7, phi)) ^ seq_len(steps) * (prices[o] - center))) / 100
  if (!is.null(scenario)) {
    stopifnot(length(scenario$CPI) == steps, all(is.finite(scenario$CPI)))
    cpi_path <- scenario$CPI / 100
  }
  other <- mean(tail((bank$NIE - comp)[known], 4L))
  inflation_factor <- cumprod((1 + cpi_path) ^ .25)
  cost_forecast <- share * (nir + n) + other * inflation_factor
  nie <- .75 * compact + .25 * cost_forecast
  list(Forecast = data.frame(Date = target_dates, II = ii, IE = ie, NIR = nir, NIE = nie),
       Rate = rate, GDP_weight = rev$GDP_weight, Compensation_share = share,
       Inflation_factor = inflation_factor)
}

# Run from the project root. Uses only the approved training observations
# for fitting. Fed scenarios, including the common macro jump-off, are inputs.
vintage <- new.env()
vintage$vintage_read_only <- TRUE
sys.source("Run_PPNR_vintage_rates_noninterest.R", envir = vintage)
fund <- vintage$fund
dir <- file.path("data_splits", "fed_2026_domestic")
out <- file.path("results", "ppnr_fed_2026")
columns <- vintage$macro_columns
n <- fund$n
stopifnot(fund$quarters[n] == "2024 Q2")
macro <- vintage$macro
series <- fund$series
read_path <- function(path, periods) {
  d <- read.csv(path, check.names = FALSE)
  stopifnot(!anyDuplicated(d$Date), all(periods %in% d$Date),
            all(columns %in% names(d)))
  result <- d[match(periods, d$Date), columns, drop = FALSE]
  stopifnot(all(is.finite(as.matrix(result))))
  result
}

# Both scenarios have the same six-quarter bridge. The primary bridge is
# flat for 2024 H2, uses the 2025 Fed baseline for 2025 Q1–Q3, and ends
# at the official 2026 scenario's common macro jump-off. No company-state
# update is made from a reported post-training quarter.
flat <- macro[rep(n, 6L), columns, drop = FALSE]
boundary <- read_path(file.path(dir, "2026_Fed_Macro_Jump_Off_2025Q4.csv"), "2025 Q4")
baseline_2025 <- read_path(file.path(fund$fed_dir, fund$scenario_files[["Fed baseline"]]),
                          paste("2025", c("Q1", "Q2", "Q3")))
bridges <- list("2025 baseline bridge" = rbind(flat[1:2, ], baseline_2025, boundary),
                "Flat bridge sensitivity" = rbind(flat[1:5, ], boundary))
evaluation <- c(paste("2026", paste0("Q", 1:4)), paste("2027", paste0("Q", 1:4)), "2028 Q1")
scenario_files <- c("Baseline" = "Baseline", "Severely adverse" = "Severely_Adverse")
fit <- fund$full_funding_fit

# Reproduce the previous compact equations using the asset-price growth
# and CRE-index changes used in the original specification.
equity <- vintage$eq_index
cre <- "Commercial Real Estate Price Index (Level)"
equity_growth <- function(x) fund$change(100 * log(x))
fit_compact <- function(y, driver) {
  dy <- fund$change(y)
  rows <- seq.int(n - fund$window + 1L, n)
  b <- stats::lm.fit(cbind(1, driver[rows], fund$lag1(dy)[rows]), dy[rows])$coefficients
  stopifnot(all(is.finite(b)), abs(b[3L]) < 1)
  b
}
income_coef <- fit_compact(series$NIR, equity_growth(macro[[equity]]))
expense_coef <- fit_compact(series$NIE, fund$change(macro[[cre]]))
compact_path <- function(y, b, driver) {
  last_change <- y[n] - y[n - 1L]
  changes <- vapply(driver, function(x) {
    last_change <<- b[1L] + b[2L] * x + b[3L] * last_change
    unname(last_change)
  }, numeric(1))
  (y[n] + cumsum(changes) + y[n]) / 2
}
project <- function(path, bridge_length) {
  pick <- bridge_length + seq_len(nrow(path) - bridge_length)
  input <- rbind(macro[n, columns, drop = FALSE], path)
  funding <- fund$funding_paths(n, fit, fund$features(path))
  market <- vintage$noninterest_path(n, vintage$scenario_fit, path)
  contrast <- list("Compact non-interest" = data.frame(
    NIR = compact_path(series$NIR, income_coef, equity_growth(input[[equity]])[-1L]),
    NIE = compact_path(series$NIE, expense_coef, fund$change(input[[cre]])[-1L])),
    "Split trading, fees and costs" = market)
  detail <- setdiff(names(market), c("NIR", "NIE"))
  do.call(rbind, lapply(names(contrast), function(model) {
    noninterest <- contrast[[model]][pick, ]
    for (field in setdiff(detail, names(noninterest))) noninterest[[field]] <- NA_real_
    base <- data.frame(Model = model, II = funding$RateMarginNII[pick] + funding$TotalMerged[pick],
                       IE = funding$TotalMerged[pick], NII = funding$RateMarginNII[pick],
                       noninterest, row.names = NULL)
    base$PPNR <- with(base, II - IE + NIR - NIE)
    base$Cumulative_PPNR <- cumsum(base$PPNR)
    base
  }))
}
# Check the compact implementation and shared funding against the 2025
# published-path run before using the new year.
for (case in names(fund$scenario_files)) {
  prior <- vintage$scenario[vintage$scenario$Scenario == case, ]
  prior_path <- read_path(file.path(fund$fed_dir, fund$scenario_files[[case]]), fund$scenario_quarters)
  check <- project(rbind(flat[1:2, ], prior_path), 2L)
  compact <- subset(check, Model == "Compact non-interest")
  split <- subset(check, Model == "Split trading, fees and costs")
  stopifnot(max(abs(compact$PPNR - prior$Rate_Margin_PPNR)) < 1e-9,
            max(abs(split$PPNR - prior$Split_PPNR)) < 1e-9)
}
keep <- c("Model", "II", "IE", "NII", "NIR", "NIE", "PPNR", "Cumulative_PPNR")
paths <- list()
scenario_inputs <- list()
split_paths <- list()
for (label in names(scenario_files)) {
  source_path <- file.path(dir, paste0("2026_Final_Supervisory_", scenario_files[[label]], "_Domestic.csv"))
  scenario <- read_path(source_path, evaluation)
  scenario_inputs[[label]] <- data.frame(Scenario = label, Quarter = evaluation, scenario, check.names = FALSE)
  for (bridge in names(bridges)) {
    b <- bridges[[bridge]]
    result <- project(rbind(b, scenario), nrow(b))
    dates <- rep(evaluation, times = length(unique(result$Model)))
    paths[[length(paths) + 1L]] <- data.frame(Bridge = bridge, Scenario = label, Quarter = dates, result[keep])
    split <- subset(result, Model == "Split trading, fees and costs")
    split_paths[[length(split_paths) + 1L]] <- data.frame(Bridge = bridge, Scenario = label,
      Quarter = evaluation, split[c("Trading", "Fees", "Other_Revenue", "Compensation", "Other_Cost")])
  }
}
paths <- do.call(rbind, paths)
split_paths <- do.call(rbind, split_paths)
stopifnot(nrow(paths) == 2L * 2L * 2L * 9L, all(is.finite(as.matrix(paths[5:11]))),
          all(paths$II > 0), all(paths$IE > 0), all(paths$NIR > 0), all(paths$NIE > 0))
pieces <- c("II", "IE", "NII", "NIR", "NIE", "PPNR")
sum_paths <- function(z) colSums(z[pieces])
cumulative <- aggregate(paths[pieces], paths[c("Bridge", "Model", "Scenario")], sum)
drivers <- do.call(rbind, lapply(split(paths, list(paths$Bridge, paths$Model), drop = TRUE), function(z) {
  base <- sum_paths(z[z$Scenario == "Baseline", ])
  adverse <- sum_paths(z[z$Scenario == "Severely adverse", ])
  delta <- (adverse - base)[c("NII", "NIR", "NIE", "PPNR")] * c(1, 1, -1, 1)
  stopifnot(abs(sum(delta[1:3]) - delta[4L]) < 1e-9)
  data.frame(Bridge = z$Bridge[1L], Model = z$Model[1L], Component = names(delta),
             Stress_Minus_Baseline_Contribution = unname(delta))
}))
# Rounded values transcribed from the official 2026 report, table A.20.
# Kept outside estimation and compared only after all projections are made.
fed <- c(NII = 44.9, NIR = 111.2, NIE = 114.2, PPNR = 41.9)
comparison <- cumulative[cumulative$Bridge == names(bridges)[1L] &
  cumulative$Scenario == "Severely adverse", c("Model", names(fed))]
for (t in names(fed)) comparison[[paste0(t, "_Minus_Fed")]] <- comparison[[t]] - fed[[t]]

if (!isTRUE(get0("fed2026_read_only", inherits = FALSE))) {
  dir.create(out, showWarnings = FALSE, recursive = TRUE)
  save_table <- function(x, name) write.csv(x, file.path(out, paste0(name, ".csv")), row.names = FALSE)
  save_table(paths, "quarterly_ppnr")
  save_table(cumulative, "nine_quarter_totals")
  save_table(drivers, "stress_vs_baseline")
  save_table(split_paths, "split_noninterest_detail")
  save_table(do.call(rbind, scenario_inputs), "scored_fed_macro_path")
  save_table(comparison, "comparison_to_fed")
  save_table(data.frame(Scenario = "Severely adverse", Horizon = "2026 Q1 to 2028 Q1",
                        as.list(fed)), "fed_table_a20")
  print(cumulative, row.names = FALSE)
  print(drivers, row.names = FALSE)
}

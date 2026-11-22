# Apply final Fed paths to the fixed training challenger under two common
# bridges. Compare additional scenario-linked credit and labor channels.
source("research_training_20261122/followup/origin_model.R")
source(file.path(out, "alfred_control_inputs.R"))
o <- nrow(bank)
bridge_length <- 6L
targets <- seq(as.Date("2024-10-01"), by = "quarter", length.out = 15L) - 1L
quarters <- quarter(targets)
case_files <- c(Baseline = "Baseline", "Severely adverse" = "Severely_Adverse")
fed_dir <- file.path(root, "data_splits/fed_2026_domestic")
columns <- c("Real GDP growth", "3-month Treasury rate", "10-year Treasury yield", "BBB corporate yield",
             "Unemployment rate", "Dow Jones Total Stock Market Index (Level)",
             "Commercial Real Estate Price Index (Level)", "CPI inflation rate")
read_fed <- function(file, periods) {
  x <- read.csv(file, check.names = FALSE)
  stopifnot(!anyDuplicated(x$Date), all(periods %in% x$Date), all(columns %in% names(x)))
  x[match(periods, x$Date), columns, drop = FALSE]
}
jump <- read_fed(file.path(fed_dir, "2026_Fed_Macro_Jump_Off_2025Q4.csv"), quarters[6L])
fed_2025 <- read_fed(file.path(root, "results/ppnr_fed_2025_severely_adverse",
                                "fed_2025_baseline_domestic.csv"), quarters[3:5])
gdp_asof <- gdp[gdp$Vintage == q[o], "Real_GDP"]
gdp_projection <- project(diff1(100 * log(gdp_asof)), steps = 6L)
flat <- m[rep(o, 5L), columns, drop = FALSE]
flat[["Real GDP growth"]] <- 100 * expm1(gdp_projection[2:6] / 25)
bridges <- list("2025 baseline bridge" = rbind(flat[1:2, ], fed_2025, jump),
                "Flat bridge with GDP projection" = rbind(flat, jump))
fed <- lapply(case_files, function(id) read_fed(file.path(fed_dir,
  paste0("2026_Final_Supervisory_", id, "_Domestic.csv")), tail(quarters, 9L)))
ctrl <- quarterly_controls(o)
spread <- m[["BBB corporate yield"]] - m[["10-year Treasury yield"]]
rows <- seq.int(o - 32L, o - 1L)
credit_beta <- max(0, unname(net_ridge(cbind(Spread = spread[rows]), ctrl$Credit[rows])[2L]))

scenario_paths <- function(bridge, scenario, baseline, link) {
  d <- rbind(bridge, scenario)
  b <- rbind(bridge, baseline)
  lag_path <- function(x) head(c(tail(m[[x]], 1L), d[[x]]), -1L)
  lag_base <- function(x) head(c(tail(m[[x]], 1L), b[[x]]), -1L)
  delta_spread <- (lag_path("BBB corporate yield") - lag_path("10-year Treasury yield")) -
    (lag_base("BBB corporate yield") - lag_base("10-year Treasury yield"))
  shifts <- cbind(
    Credit = if (link %in% c("Credit only", "Credit and unemployment")) credit_beta * delta_spread else rep(0, nrow(d)),
    Vacancies = if (link %in% c("Unemployment only", "Credit and unemployment"))
      -log(lag_path("Unemployment rate") / lag_base("Unemployment rate")) else rep(0, nrow(d)),
    Wages = rep(0, nrow(d)))
  eq <- "Dow Jones Total Stock Market Index (Level)"
  cre_key <- "Commercial Real Estate Price Index (Level)"
  rate <- d[["3-month Treasury rate"]]
  list(Short = rate, Term = d[["10-year Treasury yield"]] - rate,
       Equity = 100 * diff(log(c(m[[eq]][o], d[[eq]]))),
       CRE = diff(c(cre[o], d[[cre_key]])), CPI = d[["CPI inflation rate"]],
       GDP_growth = c(gdp_projection[1L], 25 * log1p(d[["Real GDP growth"]] / 100)),
       Control_shifts = shifts)
}
methods <- c("Damped margin change", "Independent gross lines", "Direct margin level")
variants <- expand.grid(Bridge = names(bridges), Scenario = names(fed), Interest_method = methods,
                        Control_link = c("Original independent paths", "Credit only", "Unemployment only",
                                         "Credit and unemployment"), stringsAsFactors = FALSE)
paths <- do.call(rbind, lapply(seq_len(nrow(variants)), function(i) {
  id <- variants[i, ]
  p <- scenario_paths(bridges[[id$Bridge]], fed[[id$Scenario]], fed$Baseline, id$Control_link)
  f <- tail(precompute(o, targets, scenario = p, future_gdp_growth = p$GDP_growth,
                       net_method = id$Interest_method, origin_controls = ctrl)$Forecast, 9L)
  f$NII <- with(f, II - IE)
  f$PPNR <- with(f, NII + NIR - NIE)
  f$Cumulative_PPNR <- cumsum(f$PPNR)
  data.frame(id, Quarter = tail(quarters, 9L), f, tail(p$Control_shifts, 9L), row.names = NULL)
}))
values <- c("II", "IE", "NII", "NIR", "NIE", "PPNR")
keys <- names(variants)
totals <- aggregate(paths[values], paths[keys], sum)
federal_reserve <- c(NII = 44.9, NIR = 111.2, NIE = 114.2, PPNR = 41.9)
matches <- subset(totals, Scenario == "Severely adverse")
for (k in names(federal_reserve)) matches[[paste0(k, "_less_Fed")]] <- matches[[k]] - federal_reserve[k]
baseline <- subset(totals, Scenario == "Baseline")
original <- "Original independent paths"
without <- subset(baseline, Control_link == original)[values]
stopifnot(nrow(paths) == 432L, all(is.finite(as.matrix(paths[values]))), min(paths$IE) > 0)
for (id in setdiff(variants$Control_link, original)) {
  with_link <- subset(baseline, Control_link == id)[values]
  stopifnot(max(abs(as.matrix(with_link - without))) < 1e-10)
}
write.csv(paths, file.path(out, "fed_2026_followup_paths.csv"), row.names = FALSE)
write.csv(totals, file.path(out, "fed_2026_followup_totals.csv"), row.names = FALSE)
write.csv(matches, file.path(out, "fed_2026_followup_comparison.csv"), row.names = FALSE)
write.csv(data.frame(Origin = q[o], Credit_spread_slope = credit_beta),
          file.path(out, "fed_2026_followup_credit_link.csv"), row.names = FALSE)
print(subset(totals, Interest_method == "Damped margin change"), digits = 4, row.names = FALSE)

# Attribute the severe-versus-baseline difference by averaging marginal
# effects over every ordering of the seven macro channels. A mixed path
# is a model sensitivity, not a claim that those shocks occur independently.
main_bridge <- bridges[[1L]]
base_inputs <- scenario_paths(main_bridge, fed$Baseline, fed$Baseline, "Credit and unemployment")
stress_inputs <- scenario_paths(main_bridge, fed[["Severely adverse"]], fed$Baseline,
                               "Credit and unemployment")
channels <- list("Treasury curve" = c("Short", "Term"), "GDP" = "GDP_growth",
                 "Equity prices" = "Equity", "CRE prices" = "CRE", "Inflation" = "CPI",
                 "Credit spread" = "Credit", "Unemployment" = "Vacancies")
masks <- as.matrix(expand.grid(rep(list(c(FALSE, TRUE)), length(channels))))
mix <- function(used) {
  scenario <- base_inputs
  for (j in which(used)) {
    variables <- channels[[j]]
    if (all(variables %in% names(scenario))) {
      scenario[variables] <- stress_inputs[variables]
    } else {
      scenario$Control_shifts[, variables] <- stress_inputs$Control_shifts[, variables]
    }
  }
  pred <- tail(precompute(o, targets, scenario = scenario, future_gdp_growth = scenario$GDP_growth,
                          origin_controls = ctrl)$Forecast, 9L)
  with(pred, c(Net_interest = sum(II - IE), Non_interest_revenue = sum(NIR),
               Non_interest_expense = sum(NIE), PPNR = sum(II - IE + NIR - NIE)))
}
results <- t(apply(masks, 1L, mix))
contributions <- do.call(rbind, lapply(seq_along(channels), function(j) {
  off <- which(!masks[, j])
  on <- which(masks[, j])
  n <- ncol(masks)
  count <- rowSums(masks[off, , drop = FALSE])
  weight <- 1 / (n * choose(n - 1L, count))
  contribution <- colSums((results[on, ] - results[off, ]) * weight)
  data.frame(Channel = names(channels)[j], as.list(contribution), row.names = NULL)
}))
measures <- colnames(results)
gap <- results[nrow(results), ] - results[1L, ]
stopifnot(max(abs(colSums(contributions[measures]) - gap)) < 1e-9,
          max(abs(with(contributions, PPNR - Net_interest - Non_interest_revenue + Non_interest_expense))) < 1e-9)
write.csv(contributions, file.path(out, "fed_2026_channel_contributions.csv"), row.names = FALSE)
print(contributions, digits = 4, row.names = FALSE)

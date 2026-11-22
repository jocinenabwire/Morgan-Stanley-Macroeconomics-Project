# Apply published hypothetical paths to the training-fitted challenger.
source("research_training_20261122/followup/origin_model.R")
scenarios <- c(Baseline = "fed_2025_baseline_domestic.csv",
               "Severely adverse" = "fed_2025_severely_adverse_domestic.csv")
o <- nrow(bank)
targets <- seq(as.Date("2024-10-01"), by = "quarter", length.out = 11L) - 1L
files <- file.path(root, "results/ppnr_fed_2025_severely_adverse", scenarios)
gdp_asof <- gdp[gdp$Vintage == q[o], "Real_GDP"]
gdp_bridge <- project(diff1(100 * log(gdp_asof)), steps = 3L)
equity_level <- m[["Dow Jones Total Stock Market Index (Level)"]][o]
net_methods <- c("Damped margin change", "Independent gross lines", "Direct margin level")
base <- lapply(files, function(file) {
  fed <- head(read.csv(file, check.names = FALSE), 9L)
  stopifnot(identical(fed$Date, quarter(targets)[3:11]))
  short_path <- fed[["3-month Treasury rate"]]
  term_path <- fed[["10-year Treasury yield"]] - short_path
  paths <- list(
    Short = c(rep(short[o], 2L), short_path),
    Term = c(rep(term[o], 2L), term_path),
    Equity = 100 * diff(log(c(rep(equity_level, 3L), fed[["Dow Jones Total Stock Market Index (Level)"]]))),
    CRE = diff(c(rep(cre[o], 3L), fed[["Commercial Real Estate Price Index (Level)"]])),
    CPI = c(rep(prices[o], 2L), fed[["CPI inflation rate"]])
  )
  growth <- c(gdp_bridge, 25 * log1p(fed[["Real GDP growth"]] / 100))
  do.call(rbind, lapply(net_methods, function(method) {
    res <- precompute(o, targets, scenario = paths, future_gdp_growth = growth,
                      net_method = method)$Forecast
    res <- res[3:11, ]
    res$NII <- res$II - res$IE
    res$PPNR <- res$NII + res$NIR - res$NIE
    res$Cumulative_PPNR <- cumsum(res$PPNR)
    res$GDP_growth_annualized <- fed[["Real GDP growth"]]
    res$Short_rate <- short_path
    res$CRE_index <- fed[["Commercial Real Estate Price Index (Level)"]]
    data.frame(Interest_method = method, res)
  }))
})
paths <- do.call(rbind, Map(function(n, p) data.frame(Scenario = n, p), names(scenarios), base))
values <- c("II","IE","NII","NIR","NIE","PPNR")
summary <- aggregate(paths[values], paths[c("Scenario", "Interest_method")], sum)
fed_written <- data.frame(Scenario = "Fed A.13 severely adverse", Interest_method = "Federal Reserve",
                          II = NA_real_, IE = NA_real_, NII = 36.2, NIR = 91.5, NIE = 100.7, PPNR = 27)
summary <- rbind(summary, fed_written)
stopifnot(nrow(paths) == 54L, max(abs(with(paths, PPNR - (II - IE + NIR - NIE)))) < 1e-9)
write.csv(paths, file.path(out, "fed_2025_challenger_paths.csv"), row.names = FALSE)
write.csv(summary, file.path(out, "fed_2025_challenger_totals.csv"), row.names = FALSE)
print(summary, digits = 5, row.names = FALSE)
print(aggregate(IE ~ Scenario + Interest_method, paths, min), row.names = FALSE)

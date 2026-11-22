# Reuse the 2026 projection in a private environment. Verify each
# reconstructed component against the original projection logic.
run <- new.env()
run$fed2026_read_only <- TRUE
sys.source("Run_PPNR_Fed2026_scenarios.R", envir = run)
fund <- run$fund
origin <- run$n
asset <- fund$ending$Assets[origin]
seed <- fund$rate$NetInterest[origin]
interest_fit <- run$fit$NetInterest
terms <- fund$funding_specs$NetInterest$terms
bridge <- run$bridges[["2025 baseline bridge"]]
horizon <- length(run$evaluation)
pick <- nrow(bridge) + seq_len(horizon)
totals <- function(data) vapply(data, sum, numeric(1))

# Break the production interest expense forecast into the four additive
# buckets. The merged bucket includes the signed other expense line.
decompose_path <- function(label) {
  m <- rbind(bridge, run$scenario_inputs[[label]][run$columns])
  x <- fund$features(m)
  total <- fund$funding_paths(origin, run$fit, x)
  repo <- pmax(0, fund$series$Repo[origin] +
    (x$Short - fund$observed$Short[origin]) * fund$ending$Repo[origin] / 400)
  deposits <- fund$project_rate(fund$rate$Deposits[origin], run$fit$Deposits,
    x["Short"], floor_zero = TRUE) * fund$ending$Deposits[origin] / 400
  interest <- data.frame(
    Scenario = label, Quarter = run$evaluation,
    Short = x$Short[pick], Term = x$Term[pick], Repo = repo[pick],
    Deposits = deposits[pick], Wholesale_and_other = total$Merged[pick],
    SubDebt = fund$series$SubDebt[origin],
    Gross_II = total$RateMarginNII[pick] + total$TotalMerged[pick],
    Gross_IE = total$TotalMerged[pick], Net_II = total$RateMarginNII[pick])
  saved <- subset(run$paths, Bridge == "2025 baseline bridge" &
      Scenario == label & Model == "Compact non-interest")
  stopifnot(identical(interest$Quarter, saved$Quarter),
      max(abs(interest$Gross_IE - rowSums(interest[c("Repo", "Deposits", "Wholesale_and_other", "SubDebt")]))) < 1e-9,
      max(abs(interest$Gross_II - saved$II)) < 1e-9,
      max(abs(interest$Gross_IE - saved$IE)) < 1e-9,
      max(abs(interest$Net_II - saved$NII)) < 1e-9)
  list(Interest = interest, Inputs = x)
}
baseline <- decompose_path("Baseline")
adverse <- decompose_path("Severely adverse")
modeled <- c("Gross_II", "Gross_IE", "Net_II", "Repo", "Deposits", "Wholesale_and_other", "SubDebt")
base <- totals(baseline$Interest[modeled])
stress <- totals(adverse$Interest[modeled])
gross <- data.frame(Component = modeled, Baseline = unname(base), Adverse = unname(stress),
                    Adverse_minus_baseline = unname(stress - base))

# Linear attribution of the within-model stress change by rate driver.
predict_margin <- function(path, initial = seed, fit = interest_fit) {
  fund$project_rate(initial, fit, path[terms])
}
to_dollars <- function(margin, balance = asset) sum(margin) * balance / 400
margin_path <- predict_margin(adverse$Inputs)
only_short <- baseline$Inputs
only_short$Short <- adverse$Inputs$Short
only_term <- baseline$Inputs
only_term$Term <- adverse$Inputs$Term
paths <- list(Baseline = baseline$Inputs, Short_only = only_short,
              Term_only = only_term, Adverse = adverse$Inputs)
driver_sums <- vapply(paths, function(x) to_dollars(predict_margin(x)[pick]), numeric(1))
driver_effect <- driver_sums - driver_sums[["Baseline"]]
stopifnot(abs(sum(driver_effect[c("Short_only", "Term_only")]) - driver_effect[["Adverse"]]) < 1e-9)

# Use the published 2026 A.20 dollars and percentages. As both are rounded,
# use the intersection of implied average-asset intervals, not a single
# quotient. This uses the Fed's projected output scale, never post-cutoff
# Morgan Stanley financial statement outcomes.
published <- data.frame(Item = c("NII", "NIR", "NIE", "PPNR"),
                        USD_bn = unname(run$fed[c("NII", "NIR", "NIE", "PPNR")]),
                        Pct_of_average_assets = c(3.2, 7.8, 8.0, 3.0))
published$Asset_low <- 100 * (published$USD_bn - .05) / (published$Pct_of_average_assets + .05)
published$Asset_high <- 100 * (published$USD_bn + .05) / (published$Pct_of_average_assets - .05)
bounds <- c(max(published$Asset_low), min(published$Asset_high))
stopifnot(bounds[1L] <= bounds[2L])
scale <- mean(bounds)
our_stress <- stress[["Net_II"]]
fed_net <- run$fed[["NII"]]
scaled <- to_dollars(margin_path[pick], scale)
gap <- fed_net - our_stress
asset_effect <- scaled - our_stress
remaining <- fed_net - scaled
stopifnot(abs(gap - asset_effect - remaining) < 1e-9)
comparison <- data.frame(Our_Assets = asset, Fed_Assets_Low = bounds[1L], Fed_Assets_High = bounds[2L],
  Fed_Assets_Scale_Proxy = scale, Our_NII = our_stress, NII_at_Fed_Scale = scaled, Fed_NII = fed_net,
  Scale_Effect = asset_effect, Remaining_Gap = remaining, Share_Explained_Pct = 100 * asset_effect / gap,
  Our_Annualized_NII_Pct = 400 * our_stress / (horizon * asset),
  Fed_Implied_Annualized_NII_Pct = 400 * fed_net / (horizon * scale))

# Vary the inherited margin while holding parameters, balances and macro
# constant. The same 100-bp perturbation at the scenario start illustrates
# the effect of replacing the seed closer to Q1 2026.
a <- adverse$Inputs
test_case <- function(label, nii) data.frame(Sensitivity = label, Nine_Q_NII = nii,
                                             Change_vs_original = nii - our_stress)
recent <- tail(fund$rate$NetInterest, 12L)
sens <- rbind(
  test_case("Original 2024 Q2 seed", our_stress),
  test_case("Lowest margin in last 12 training quarters as seed",
            to_dollars(predict_margin(a, min(recent))[pick])),
  test_case("Highest margin in last 12 training quarters as seed",
            to_dollars(predict_margin(a, max(recent))[pick])),
  test_case("Seed plus 100 bp at 2024 Q2", to_dollars(predict_margin(a, seed + 1)[pick])),
  test_case("Seed plus 100 bp at Fed jump-off",
    to_dollars(predict_margin(a[pick, ], margin_path[nrow(bridge)] + 1))),
  test_case("Restore last reported 2024 Q2 margin at Fed jump-off",
    to_dollars(predict_margin(a[pick, ], seed))),
  test_case("Use Fed-implied asset scale, same margin forecast", scaled),
  test_case("Repeat observed 2024 Q2 dollar NII", horizon * fund$series$NII[origin])
)
for (w in c(16L, 24L, 40L, 60L)) {
  alt <- fund$profile_fit(fund$rate$NetInterest, fund$observed[terms],
    seq.int(origin - w + 1L, origin))
  sens <- rbind(sens, test_case(paste("Re-estimate on last", w, "training quarters"),
    to_dollars(predict_margin(a, fit = alt)[pick])))
}
stopifnot(abs((sens$Change_vs_original[4L] - sum(interest_fit$phi^pick) * asset / 400)) < 1e-9,
          abs((sens$Change_vs_original[5L] - sum(interest_fit$phi^seq_len(horizon)) * asset / 400)) < 1e-9)
diag <- data.frame(Lag = interest_fit$phi, Intercept = interest_fit$coefficients[["Intercept"]],
  Short = interest_fit$coefficients[["Short"]], Term = interest_fit$coefficients[["Term"]],
  Origin_Margin_Annual_Pct = seed, At_Jump_Off_Margin_Pct = margin_path[nrow(bridge)],
  Cutoff_Weight_in_First_Scored_Quarter = interest_fit$phi^pick[1L],
  Last_Observed_NII = fund$series$NII[origin])
gross_counterfactuals <- data.frame(
  Condition = c("Keep our expense, solve for gross interest income",
                "Keep our gross income, solve for interest expense"),
  Gross_II = c(fed_net + stress[["Gross_IE"]], stress[["Gross_II"]]),
  Gross_IE = c(stress[["Gross_IE"]], stress[["Gross_II"]] - fed_net))
stopifnot(all(abs(with(gross_counterfactuals, Gross_II - Gross_IE) - fed_net) < 1e-9))

out <- file.path("results", "ppnr_fed_2026_net_interest")
dir.create(out, showWarnings = FALSE, recursive = TRUE)
save <- function(d, name) write.csv(d, file.path(out, paste0(name, ".csv")), row.names = FALSE)
save(rbind(baseline$Interest, adverse$Interest), "quarterly_interest")
save(gross, "interest_totals")
save(data.frame(Scenario = names(driver_sums), Total_NII = unname(driver_sums),
                Change_vs_baseline = unname(driver_effect)), "macro_driver_effects")
save(diag, "net_interest_equation")
save(sens, "starting_point_sensitivities")
save(published, "fed_table_a20_asset_inference")
save(comparison, "scale_vs_margin_gap")
save(gross_counterfactuals, "gross_counterfactuals")
print(gross, row.names = FALSE)
print(comparison, row.names = FALSE)
print(sens, row.names = FALSE)

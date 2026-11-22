# Indicative scenario channel based on three published Wealth Management roll-forwards.
# None of the SEC measures enters training or is treated as equal to a Y-9C line.
out <- "research_training_20261122/followup"
d <- read.csv(file.path(out, "fee_based_assets_pilot.csv"))
x <- with(d, Opening_fee_assets_USD_bn + Inflows_USD_bn - Outflows_USD_bn + Market_impact_USD_bn)
stopifnot(all(x == d$Closing_fee_assets_USD_bn), identical(tail(d$Quarter, 1L), "2024 Q2"))
d$Mean_fee_assets_USD_bn <- with(d, (Opening_fee_assets_USD_bn + Closing_fee_assets_USD_bn) / 2)
d$Illustrative_advisory_USD_bn <- with(d, Mean_fee_assets_USD_bn * Reported_advisory_fee_bps / 40000)
d$Gap_to_reported_segment_revenue_USD_bn <- with(d, WM_asset_management_revenue_USD_bn - Illustrative_advisory_USD_bn)

# Use a fixed fee rate and vary the assets over four quarters. This shows the
# isolated fee channel; it does not assume the total asset management line
# consists entirely of average fee assets multiplied by the disclosed rate.
last <- tail(d, 1L)
h <- 1:9
cases <- do.call(rbind, lapply(c(-.1, 0, .1), function(change) {
  start <- last$Closing_fee_assets_USD_bn * (1 + change * pmin(1, (h - 1L) / 4))
  end <- last$Closing_fee_assets_USD_bn * (1 + change * pmin(1, h / 4))
  fee <- (start + end) / 2 * last$Reported_advisory_fee_bps / 40000
  data.frame(Fee_assets_change_by_Q4 = change, Lead = h, Starting_assets_USD_bn = start,
             Ending_assets_USD_bn = end, Illustrative_advisory_USD_bn = fee,
             Advisory_change_USD_bn = fee - last$Closing_fee_assets_USD_bn *
               last$Reported_advisory_fee_bps / 40000)
}))
summary <- aggregate(cases[c("Illustrative_advisory_USD_bn","Advisory_change_USD_bn")],
                     list(Fee_assets_change_by_Q4 = cases$Fee_assets_change_by_Q4), sum)
write.csv(d, file.path(out, "fee_based_assets_bridge_check.csv"), row.names = FALSE)
write.csv(cases, file.path(out, "fee_asset_sensitivity.csv"), row.names = FALSE)
print(d[c("Quarter","Illustrative_advisory_USD_bn","Gap_to_reported_segment_revenue_USD_bn")],
      digits = 4, row.names = FALSE)
print(summary, digits = 4, row.names = FALSE)

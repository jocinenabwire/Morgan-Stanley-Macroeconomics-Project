# Training-only audit of the already evaluated direct NII/compact model.
# Its four-component paths are carried forward as the comparison.
prior <- new.env()
prior$presentation_read_only <- TRUE
sys.source("Run_PPNR_presentation_candidates.R", envir = prior)
input <- read.csv(file.path("results", "ppnr_rate_regime_training", "forecasts.csv"))
q <- prior$quarters
stopifnot(tail(q, 1L) == "2024 Q2", all(input$Target %in% q), all(input$Origin < input$Target))
baseline <- subset(input, Model == "Repeat last PPNR")
original <- subset(input, Model == "Direct NII macro + compact")
keys <- c("Origin", "Target", "Lead")
stopifnot(identical(unname(as.matrix(baseline[keys])), unname(as.matrix(original[keys]))))
y <- prior$target_values
short <- "3-month Treasury rate"
ten <- "10-year Treasury yield"
fields <- c("II", "IE", "NII", "NIR", "NIE", "PPNR")
means_by_origin <- function(z, steps, width) {
  vapply(z, function(origin) mean(tail(steps[seq_len(origin)], width)), numeric(1))
}
origins <- match(original$Origin, q)
original$NIR_Mean4 <- means_by_origin(origins, y$NIR, 4L)
original$NIR_Mean8 <- means_by_origin(origins, y$NIR, 8L)
original$NIE_Mean4 <- means_by_origin(origins, y$NIE, 4L)
original$NII_Last <- y$NII[origins]
stopifnot(max(abs(original$NII_Last - baseline$Forecast_NII)) < 1e-12)

# Change one block at a time to separate the forecast effects. Realized
# Treasury yields are used only in explicitly labeled diagnostic paths.
project_nii <- function(o, fitted, spec, future) {
  j <- seq_len(nrow(future))
  m <- rbind(prior$macro[c(o - 1L, o), prior$macro_columns], future[prior$macro_columns])
  b <- prior$balance[c(o - 1L, o, rep(o, length(j))), ]
  x <- tail(prior$macro_features(m, b), length(j))
  prior$project_component(spec, fitted, x, tail(b, length(j)))
}
decompose_nii <- function(z) {
  o <- match(z$Origin[1L], q)
  h <- z$Lead
  spec <- prior$components$NII_macro
  fit <- prior$estimate_component(spec, o)
  paths <- prior$make_origin_macro(o)
  flat <- project_nii(o, fit, spec, paths$Flat)[h]
  anchored <- project_nii(o, fit, spec, paths$Anchored)[h]
  actual_rate <- paths$Flat[h, ]
  actual_rate[c(short, ten)] <- prior$macro[o + h, c(short, ten)]
  realized <- project_nii(o, fit, spec, actual_rate)
  stopifnot(max(abs(anchored - z$Forecast_NII)) < 1e-9)
  history <- y$NII[seq_len(o)]
  recent_slope <- lm.fit(cbind(1, seq_len(8L)), tail(history, 8L))$coefficients[2L]
  no_reversion <- tail(history, 1L) + anchored - flat
  data.frame(Origin = z$Origin, Target = z$Target, Lead = h,
    NII_Last = z$NII_Last, NII_Observed = z$Actual_NII,
    NII_Macro = anchored, NII_Flat_Rates = flat, NII_Realized_Rates = realized,
    NII_Origin_Anchor = no_reversion,
    NII_Origin_Anchor_Recent_Trend = no_reversion + recent_slope * cumsum(.7^(h-1L)),
    Own_Lag = unname(fit$Beta["Lag"]), Short_Coefficient = unname(fit$Beta["Short"]),
    Term_Coefficient = unname(fit$Beta["TermSpread"]),
    Intercept = unname(fit$Beta["Intercept"]))
}
nii <- do.call(rbind, lapply(split(original, original$Origin), decompose_nii))
nii <- nii[match(paste(original$Origin, original$Lead), paste(nii$Origin, nii$Lead)), ]
stopifnot(identical(nii$Origin, original$Origin), identical(nii$Lead, original$Lead))

# An adaptive comparison selects a pre-specified revenue anchor using
# earlier complete four-quarter paths only. It optimizes revenue MAE and
# never consults later outcomes for the current forecast.
weights <- c(0, .5, 1)
actual_nir <- original$Actual_NIR
revenue_weight <- function(origin) {
  eligible <- unique(original$Origin[original$Lead == 4L & original$Target <= origin])
  recent <- tail(eligible, 8L)
  fit_rows <- original$Origin %in% recent & original$Lead <= 4L
  if (length(recent) < 4L) return(0)
  stopifnot(all(original$Target[fit_rows] <= origin))
  errors <- vapply(weights, function(w) {
    forecast <- (1 - w) * original$Forecast_NIR[fit_rows] + w * original$NIR_Mean8[fit_rows]
    mean(abs(forecast - actual_nir[fit_rows]))
  }, numeric(1))
  weights[which.min(errors)]
}
origin_weights <- setNames(vapply(unique(original$Origin), revenue_weight, numeric(1)),
                           unique(original$Origin))
w <- unname(origin_weights[original$Origin])
results <- list()
forecast_block <- function(label, net, nir = original$Forecast_NIR,
                           nie = original$Forecast_NIE, type = "Forecast") {
  ie <- original$Forecast_IE
  data.frame(original[keys], Model = label, Type = type,
            Forecast_II = net + ie, Forecast_IE = ie, Forecast_NII = net,
            Forecast_NIR = nir, Forecast_NIE = nie, Forecast_PPNR = net + nir - nie,
            original[paste0("Actual_", fields)], row.names = NULL)
}
results[["Benchmark"]] <- data.frame(baseline[keys], Model = baseline$Model, Type = "Forecast",
  baseline[paste0("Forecast_", fields)], baseline[paste0("Actual_", fields)], row.names = NULL)
results[["Model"]] <- forecast_block("Original direct NII + compact", nii$NII_Macro)
results[["Repeat interest"]] <- forecast_block("Repeat NII + compact", nii$NII_Last)
results[["Half interest"]] <- forecast_block("Half macro, half last NII + compact",
  (nii$NII_Last + nii$NII_Macro) / 2)
results[["Anchored interest"]] <- forecast_block("Origin-anchored NII response + compact", nii$NII_Origin_Anchor)
results[["Anchored interest trend"]] <- forecast_block("Origin-anchored NII + damped local trend",
  nii$NII_Origin_Anchor_Recent_Trend)
results[["Repeat interest, blend income 4"]] <- forecast_block("Repeat NII + blend NIR with 4Q average",
  nii$NII_Last, (original$Forecast_NIR + original$NIR_Mean4) / 2)
results[["Repeat interest, blend income 8"]] <- forecast_block("Repeat NII + blend NIR with 8Q average",
  nii$NII_Last, (original$Forecast_NIR + original$NIR_Mean8) / 2)
results[["Repeat interest adaptive"]] <- forecast_block("Repeat NII + origin-selected NIR anchor weight",
  nii$NII_Last, (1 - w) * original$Forecast_NIR + w * original$NIR_Mean8)
results[["NII only"]] <- forecast_block("Direct NII + last non-interest components",
  nii$NII_Macro, baseline$Forecast_NIR, baseline$Forecast_NIE, "Ablation")
results[["Flat rates"]] <- forecast_block("Original NII equation with flat rates",
  nii$NII_Flat_Rates, type = "Rate diagnostic")
results[["Observed rates"]] <- forecast_block("Original NII equation with realized Treasury rates",
  nii$NII_Realized_Rates, type = "Rate diagnostic")
p <- do.call(rbind, results)
stopifnot(all(is.finite(as.matrix(p[paste0("Forecast_", fields)]))),
          max(abs(p$Forecast_II - p$Forecast_IE + p$Forecast_NIR - p$Forecast_NIE - p$Forecast_PPNR)) < 1e-9)
for (t in fields) p[[paste0("Error_", t)]] <- p[[paste0("Forecast_", t)]] - p[[paste0("Actual_", t)]]
p$Error_Net_Noninterest <- p$Error_NIR - p$Error_NIE
p$Offset <- p$Error_NII * p$Error_Net_Noninterest < 0
stopifnot(max(abs(p$Error_PPNR - p$Error_NII - p$Error_Net_Noninterest)) < 1e-9)

late <- p$Origin >= "2020 Q3" & p$Origin <= "2022 Q1"
groups <- list("All 20, H1–9" = p$Origin <= "2022 Q1",
  "Early five, H1–9" = p$Origin <= "2018 Q2",
  "Late seven, H1–9" = late, "Late seven, H7–9" = late & p$Lead >= 7L,
  "Hike-era five, H1–4" = p$Origin >= "2022 Q2" & p$Lead <= 4L)
measure <- function(z, target) {
  error <- z[[paste0("Error_", target)]]
  actual <- z[[paste0("Actual_", target)]]
  data.frame(Component = target, MAE = mean(abs(error)), Bias = mean(error),
    MAPE = if (any(actual == 0)) NA_real_ else mean(100 * abs(error / actual)))
}
all_scores <- do.call(rbind, lapply(names(groups), function(scope) {
  blocks <- split(p[groups[[scope]], ], p$Model[groups[[scope]]])
  do.call(rbind, lapply(blocks, function(z) {
    x <- do.call(rbind, lapply(fields, function(t) measure(z, t)))
    data.frame(Scope = scope, Model = z$Model[1L], Type = z$Type[1L], Origins = length(unique(z$Origin)),
               Forecasts = nrow(z), Offset_Share = mean(z$Offset), x)
  }))
}))
by_lead <- do.call(rbind, lapply(split(p[late, ], list(p$Model[late], p$Lead[late]), drop = TRUE), function(z) {
  x <- do.call(rbind, lapply(fields, function(t) measure(z, t)))
  data.frame(Model = z$Model[1L], Lead = z$Lead[1L], Origins = length(unique(z$Origin)),
    Net_Noninterest_Bias = mean(z$Error_Net_Noninterest), x)
}))
comparison <- subset(all_scores, Component == "PPNR" & Type == "Forecast",
                     select = c("Scope", "Model", "MAPE", "MAE", "Bias", "Offset_Share"))
interest_scores <- subset(all_scores, Component == "NII" & Type == "Forecast",
                          select = c("Scope", "Model", "MAE", "Bias"))
names(interest_scores)[3:4] <- c("NII_MAE", "NII_Bias")
comparison <- merge(comparison, interest_scores, by = c("Scope", "Model"))
out <- file.path("results", "ppnr_net_interest_repair")
dir.create(out, showWarnings = FALSE, recursive = TRUE)
write <- function(z, name) write.csv(z, file.path(out, paste0(name, ".csv")), row.names = FALSE)
write(p, "forecasts_and_component_errors")
write(nii, "net_interest_path_decomposition")
write(all_scores, "component_scores")
write(by_lead, "later_component_scores_by_horizon")
write(comparison, "repair_summary")
write(data.frame(Origin = names(origin_weights), NIR_Weight_on_Trailing8 = unname(origin_weights)), "adaptive_revenue_weights")
print(subset(comparison, Scope %in% c("Late seven, H1–9", "Late seven, H7–9", "Hike-era five, H1–4"))[
  c("Scope", "Model", "MAPE", "MAE", "NII_MAE")], row.names = FALSE)

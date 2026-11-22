# Compare existing forecasts with repeating components. The only input
# is the archived training forecast table, which ends at 2024 Q2.
file <- file.path("results", "ppnr_rate_regime_training", "forecasts.csv")
input <- read.csv(file)
stopifnot(all(input$Target <= "2024 Q2"), all(input$Target > input$Origin))
keys <- c("Origin", "Target", "Lead")
gross <- c("II", "IE", "NIR", "NIE")
targets <- c(gross, "NII", "PPNR")
baseline_name <- "Repeat last PPNR"
model_names <- c(baseline_name, "Corrected OLS AR1", "Direct NII macro + compact",
                 "Anchored NII + trailing four")
paths <- setNames(lapply(model_names, function(x) subset(input, Model == x)), model_names)
bench <- paths[[baseline_name]]
for (z in paths) {
  stopifnot(identical(unname(as.matrix(z[keys])), unname(as.matrix(bench[keys]))))
  for (t in targets) {
    stopifnot(identical(z[[paste0("Actual_", t)]], bench[[paste0("Actual_", t)]]))
  }
}
periods <- list(
  "All 20, H1–9" = bench$Origin <= "2022 Q1",
  "Early five, H1–9" = bench$Origin <= "2018 Q2",
  "Late seven, H1–9" = bench$Origin >= "2020 Q3" & bench$Origin <= "2022 Q1",
  "Late seven, H7–9" = bench$Origin >= "2020 Q3" & bench$Origin <= "2022 Q1" & bench$Lead >= 7L,
  "Hike-era five, H1–4" = bench$Origin >= "2022 Q2" & bench$Lead <= 4L)
actual <- function(t) bench[[paste0("Actual_", t)]]
get <- function(z, t) z[[paste0("Forecast_", t)]]
mape <- function(f, a) {
  stopifnot(all(a != 0))
  mean(100 * abs(f - a) / abs(a))
}

comparison <- do.call(rbind, lapply(names(periods), function(scope) {
  rows <- periods[[scope]]
  do.call(rbind, lapply(setdiff(model_names, baseline_name), function(label) {
    z <- paths[[label]]
    do.call(rbind, lapply(targets, function(t) {
      y <- actual(t)[rows]
      model <- get(z, t)[rows]
      last <- get(bench, t)[rows]
      a <- mape(model, y)
      b <- mape(last, y)
      data.frame(Scope = scope, Model = label, Component = t, Origins = length(unique(z$Origin[rows])),
        Cells = sum(rows), Model_MAPE = a, Last_MAPE = b,
        Model_MAE = mean(abs(model - y)), Last_MAE = mean(abs(last - y)),
        Better_MAPE = if (a < b) "Existing forecast" else "Repeat last")
    }))
  }))
}))
by_horizon <- do.call(rbind, lapply(setdiff(model_names, baseline_name), function(label) {
  z <- paths[[label]]
  do.call(rbind, lapply(1:9, function(h) {
    rows <- periods[["Late seven, H1–9"]] & bench$Lead == h
    do.call(rbind, lapply(targets, function(t) {
      a <- actual(t)[rows]
      model <- get(z, t)[rows]
      last <- get(bench, t)[rows]
      data.frame(Model = label, Lead = h, Component = t, Origins = sum(rows),
        Model_MAPE = mape(model, a), Last_MAPE = mape(last, a),
        Model_MAE = mean(abs(model - a)), Last_MAE = mean(abs(last - a)))
    }))
  }))
}))

# Do not average forecast errors across components. Select using the
# component forecast rule, then rebuild PPNR in dollars and measure it.
choose <- function(label, rows, items) {
  z <- paths[[label]]
  ask <- function(t) {
    a <- actual(t)[rows]
    mape(get(z, t)[rows], a) < mape(get(bench, t)[rows], a)
  }
  setNames(vapply(items, ask, logical(1)), items)
}
picked <- function(label, method, z, decisions) {
  if ("NII" %in% names(decisions)) {
    decisions[["II"]] <- decisions[["NII"]]
    decisions[["IE"]] <- decisions[["NII"]]
  }
  b <- setNames(lapply(gross, function(t) {
    ifelse(decisions[[t]], get(z, t), get(bench, t))
  }), gross)
  b$NII <- with(b, II - IE)
  b$PPNR <- with(b, NII + NIR - NIE)
  stopifnot(max(abs(b$PPNR - (b$II - b$IE + b$NIR - b$NIE))) < 1e-10)
  predicted <- as.data.frame(b)
  names(predicted) <- paste0("Forecast_", names(predicted))
  data.frame(bench[keys], Strategy = label, Reference = method, predicted, row.names = NULL)
}
record <- list()
audit <- list()
append_path <- function(label, reference, decisions) {
  record[[label]] <<- picked(label, reference, paths[[reference]], decisions)
}
strategy <- function(label, reference, decided_by, items, row_filter) {
  conditions <- choose(reference, row_filter, items)
  audit[[label]] <<- data.frame(Strategy = label, Reference = reference, Selection = decided_by,
    Component = items, Rule = ifelse(conditions, "Existing forecast", "Repeat last"))
  append_path(label, reference, lapply(conditions, rep, times = nrow(bench)))
}
append_path(baseline_name, baseline_name, setNames(rep(list(rep(FALSE, nrow(bench))), 4L), gross))
for (reference in setdiff(model_names, baseline_name)) {
  append_path(reference, reference, setNames(rep(list(rep(TRUE, nrow(bench))), 4L), gross))
}
for (reference in c("Corrected OLS AR1", "Direct NII macro + compact")) {
  for (t in gross) {
    take <- setNames(rep(list(rep(TRUE, nrow(bench))), 4L), gross)
    take[[t]] <- rep(FALSE, nrow(bench))
    append_path(paste(reference, "repeat", t), reference, take)
  }
  for (scope in c("Early five, H1–9", "Late seven, H1–9")) {
    cohort <- if (startsWith(scope, "Early")) "early-fixed" else "late-selected in training"
    strategy(paste(reference, cohort, "gross mix"), reference, scope, gross, periods[[scope]])
  }
}

direct <- "Direct NII macro + compact"
net_items <- c("NII", "NIR", "NIE")
append_path("Repeat both interest lines + compact non-interest", direct,
  list(NII = rep(FALSE, nrow(bench)), NIR = rep(TRUE, nrow(bench)), NIE = rep(TRUE, nrow(bench))))
audit[["Repeat both interest lines + compact non-interest"]] <- data.frame(
  Strategy = "Repeat both interest lines + compact non-interest", Reference = direct,
  Selection = "Controlled substitution", Component = gross,
  Rule = c("Repeat last", "Repeat last", "Existing forecast", "Existing forecast"))
for (scope in c("Early five, H1–9", "Late seven, H1–9")) {
  cohort <- if (startsWith(scope, "Early")) "early-fixed" else "late-selected in training"
  strategy(paste("Direct net interest", cohort, "mix"), direct, scope, net_items, periods[[scope]])
}

# Strict chronological preference rule. At each origin choose from up to
# seven earlier forecast paths whose ninth quarter has already finished.
# Before five complete paths exist, repeat every component.
all_origins <- unique(bench$Origin)
walk <- list()
for (reference in c("Corrected OLS AR1", direct)) {
  items <- if (reference == direct) net_items else gross
  rule <- lapply(all_origins, function(o) {
    usable <- tail(bench$Origin[bench$Lead == 9L & bench$Target <= o], 7L)
    rows <- bench$Origin %in% usable
    stopifnot(all(bench$Target[rows] <= o))
    decisions <- if (length(usable) >= 5L) choose(reference, rows, items) else
      setNames(rep(FALSE, length(items)), items)
    data.frame(Origin = o, Reference = reference, Complete_Paths = length(usable), t(decisions),
               check.names = FALSE)
  })
  rules <- do.call(rbind, rule)
  walk[[reference]] <- do.call(rbind, lapply(items, function(t) {
    data.frame(Origin = rules$Origin, Reference = reference, Complete_Paths = rules$Complete_Paths,
      Component = t, Rule = ifelse(rules[[t]], "Existing forecast", "Repeat last"))
  }))
  decisions <- setNames(lapply(items, function(t) rules[[t]][match(bench$Origin, rules$Origin)]), items)
  append_path(paste(reference, "origin-selected mix"), reference, decisions)
}

measure <- function(z, scope) {
  rows <- periods[[scope]]
  data <- do.call(rbind, lapply(targets, function(t) {
    a <- actual(t)[rows]
    f <- get(z, t)[rows]
    data.frame(Component = t, MAPE = mape(f, a), MAE = mean(abs(f - a)), Bias = mean(f - a))
  }))
  data.frame(Scope = scope, Strategy = z$Strategy[1L], Reference = z$Reference[1L],
    Origins = length(unique(z$Origin[rows])), Cells = sum(rows), data)
}
scores <- do.call(rbind, lapply(names(periods), function(scope) {
  do.call(rbind, lapply(record, measure, scope = scope))
}))
result <- do.call(rbind, record)
for (t in targets) result[[paste0("Actual_", t)]] <- rep(actual(t), times = length(record))
late <- subset(result, Origin >= "2020 Q3" & Origin <= "2022 Q1")
ppnr_by_horizon <- do.call(rbind, lapply(split(late, list(late$Strategy, late$Lead), drop = TRUE), function(d) {
  data.frame(Strategy = d$Strategy[1L], Lead = d$Lead[1L], Origins = nrow(d),
    MAPE = mape(d$Forecast_PPNR, d$Actual_PPNR), MAE = mean(abs(d$Forecast_PPNR - d$Actual_PPNR)))
}))
stopifnot(all(ppnr_by_horizon$Origins == 7L))
out <- file.path("results", "ppnr_component_repeat_training")
dir.create(out, recursive = TRUE, showWarnings = FALSE)
save <- function(z, file) write.csv(z, file.path(out, paste0(file, ".csv")), row.names = FALSE)
save(comparison, "component_repeat_comparison")
save(by_horizon, "later_component_by_horizon")
save(scores, "assembled_model_scores")
save(ppnr_by_horizon, "assembled_ppnr_by_horizon")
save(result, "assembled_model_forecasts")
save(do.call(rbind, audit), "fixed_component_choices")
save(do.call(rbind, walk), "origin_selected_component_choices")
print(subset(scores, Scope == "Late seven, H1–9" & Component == "PPNR")[
  c("Strategy","MAPE","MAE")], row.names = FALSE)

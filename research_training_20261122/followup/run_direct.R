# Run from the repository root. No test-period outcomes or macro actuals are used.
out <- "research_training_20261122/followup"
root <- "."
input <- "data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv"
train <- read.csv(file.path(root, input), check.names = FALSE)
quarter <- function(x) {
  d <- as.Date(x)
  paste(format(d, "%Y"), paste0("Q", (as.integer(format(d, "%m")) - 1L) %/% 3L + 1L))
}
q <- quarter(train$Date)
stopifnot(length(q) == 62L, tail(q, 1L) == "2024 Q2", !anyDuplicated(q))
components <- c(II = "Total interest income", IE = "Total interest expense",
                NIR = "Total noninterest income", NIE = "Total noninterest expense")
y <- setNames(train[unname(components)] / 1e6, names(components))
previous <- read.csv("research_training_20261122/forecasts.csv", check.names = FALSE)
stopifnot(max(previous$Target) == "2024 Q2", all(previous$Origin < previous$Target))
gaps <- read.csv(file.path(root, "results/ppnr_component_output_gaps_training/indicators.csv"),
                 check.names = FALSE)
macro <- read.csv(file.path(root, "2025-Table_1A_Historic_Domestic.csv"),
                  nrows = 194L, check.names = FALSE)
macro <- macro[match(q, macro$Date), ]
stopifnot(identical(gaps$Quarter, q), identical(macro$Date, q),
          all(macro[["Scenario Name"]] == "Actual"))
credit_raw <- read.csv(file.path(root, "data_splits/training_macro/cycle_indicators/NFCICREDIT.csv"))
stopifnot(max(credit_raw$observation_date) <= "2024-06-30")
credit <- with(credit_raw, tapply(NFCICREDIT, quarter(observation_date), mean))
lagged <- function(x, k) c(rep(NA_real_, k), head(x, -k))
trailing <- function(x, k) as.numeric(stats::filter(x, rep(1 / k, k), sides = 1L))
horizon <- 9L
window <- 32L
origins <- seq.int(34L, 53L)
reference <- "Hamilton / 2% GDP gap forecast average"
benchmark <- "Repeat last PPNR"
archived_hybrid <- "Archived repeat-interest hybrid"

features <- function(z) {
  avg <- trailing(z, 4L)
  list(
    own = cbind(Change4 = (z - lagged(z, 4L)) / avg, Deviation = z / avg - 1),
    macro = cbind(Gap_change = lagged(gaps[["GDP gap vs 2% trend"]] -
                                      lagged(gaps[["GDP gap vs 2% trend"]], 4L), 1L),
                  Credit = lagged(unname(credit[q]), 1L),
                  CRE_return = lagged(100 * (log(macro[["Commercial Real Estate Price Index (Level)"]]) -
                    lagged(log(macro[["Commercial Real Estate Price Index (Level)"]]), 4L)), 1L))
  )
}
seasons <- function(z, from, steps) z[from - ((-steps) %% 4L)]
scaled_drift <- function(z, from, steps) {
  idx <- seq.int(from - 11L, from)
  annual <- median(z[idx] / z[idx - 4L] - 1)
  # Damping caps how much a recently observed trend can compound.
  seasons(z, from, steps) * (1 + annual * (.85 * (1 - .85 ^ steps) / .15) / 4)
}
fit_count <- 0L
direct <- function(z, features, origin, anchor, include_macro, penalty) {
  avg <- trailing(z, 4L)
  xi <- features$own
  if (include_macro) xi <- cbind(xi, features$macro)
  base <- switch(anchor, level = function(t, h) z[t], seasonal = function(t, h) seasons(z, t, h))
  vapply(seq_len(horizon), function(h) {
    # Past starting dates and each of their h-step targets fall inside the window.
    rows <- seq.int(max(5L, origin - window + 1L), origin - h)
    rows <- rows[complete.cases(xi[rows, ]) & is.finite(avg[rows])]
    stopifnot(length(rows) >= 18L, all(rows + h <= origin), all(is.finite(xi[origin, ])))
    x <- xi[rows, , drop = FALSE]
    center <- colMeans(x)
    scl <- apply(x, 2L, sd)
    scl[scl < 1e-9] <- 1
    x <- cbind(1, sweep(sweep(x, 2L, center), 2L, scl, "/"))
    current <- c(1, (xi[origin, ] - center) / scl)
    response <- (z[rows + h] - base(rows, h)) / avg[rows]
    beta <- solve(crossprod(x) + diag(c(0, rep(penalty * nrow(x), ncol(x) - 1L))), crossprod(x, response))
    fit_count <<- fit_count + 1L
    base(origin, h) + avg[origin] * sum(current * beta)
  }, 0.0)
}

varieties <- data.frame(
  Model = c("Direct dollar own", "Direct dollar plus macro", "Direct seasonal own", "Direct seasonal plus macro"),
  Anchor = rep(c("level", "seasonal"), each = 2L),
  Macro = rep(c(FALSE, TRUE), 2L)
)
forecast_origin <- function(o) {
  leads <- seq_len(horizon)
  z <- lapply(y, function(x) rep(x[o], horizon))
  targets <- o + leads
  terms <- c("NIR", "NIE")
  prior <- function(model, series) {
    d <- subset(previous, Origin == q[o] & Model == model & Series == series)
    stopifnot(identical(d$Target, q[targets]), identical(d$Lead, leads))
    d$Forecast
  }
  records <- function(model, p) {
    p$NII <- p$II - p$IE
    p$Net_Noninterest <- p$NIR - p$NIE
    p$PPNR <- p$NII + p$Net_Noninterest
    actual <- c(as.list(y[targets, ]), list(NII = train[["Net interest income"]][targets] / 1e6,
       Net_Noninterest = y$NIR[targets] - y$NIE[targets], PPNR = train$PPNR[targets] / 1e6))
    scale <- function(x) mean(abs(diff(x[seq.int(o - window + 1L, o)])))
    full <- c(as.list(y), list(NII = train[["Net interest income"]] / 1e6,
       Net_Noninterest = y$NIR - y$NIE, PPNR = train$PPNR / 1e6))
    do.call(rbind, lapply(names(p), function(k) {
      data.frame(Model = model, Series = k, Origin = q[o], Target = q[targets], Lead = leads,
                 Forecast = p[[k]], Actual = actual[[k]], Scale = scale(full[[k]]))
    }))
  }
  pack <- function(nir, nie) c(z[c("II", "IE")], list(NIR = nir, NIE = nie))
  rec <- c(lapply(c(benchmark, archived_hybrid, reference), function(model) {
      records(model, lapply(setNames(names(z), names(z)), function(k) prior(model, k)))
    }), list(
      records("Seasonal non-interest", pack(seasons(y$NIR, o, leads), seasons(y$NIE, o, leads))),
      records("Damped seasonal non-interest", pack(scaled_drift(y$NIR, o, leads), scaled_drift(y$NIE, o, leads))),
      records("Trailing four non-interest", pack(rep(mean(tail(y$NIR[seq_len(o)], 4L)), horizon),
                                                  rep(mean(tail(y$NIE[seq_len(o)], 4L)), horizon)))
    ))
  reference_nir <- prior(reference, "NIR")
  reference_nie <- prior(reference, "NIE")
  for (j in seq_len(nrow(varieties))) {
    spec <- varieties[j, ]
    p <- lapply(setNames(terms, terms), function(k) {
      direct(y[[k]], features(y[[k]]), o, spec$Anchor, spec$Macro, penalty = .3)
    })
    rec <- c(rec, list(records(spec$Model, pack(p$NIR, p$NIE)),
                       records(paste(spec$Model, "revenue only"), pack(p$NIR, reference_nie)),
                       records(paste(spec$Model, "expense only"), pack(reference_nir, p$NIE)),
                       records(paste(spec$Model, "+ GDP average"),
                               pack(.5 * (p$NIR + reference_nir), reference_nie))))
  }
  do.call(rbind, rec)
}

f <- do.call(rbind, lapply(origins, forecast_origin))
stopifnot(!anyDuplicated(f[c("Model", "Series", "Origin", "Lead")]),
          all(is.finite(f$Forecast)), max(f$Target) == "2024 Q2")
f$Error <- f$Forecast - f$Actual
f$APE <- ifelse(abs(f$Actual) > 1e-8, 100 * abs(f$Error) / abs(f$Actual), NA_real_)
groups <- list("All 20" = rep(TRUE, nrow(f)), "Late seven" = f$Origin >= "2020 Q3",
               "All 20 Q7–9" = f$Lead >= 7, "Late seven Q7–9" = f$Origin >= "2020 Q3" & f$Lead >= 7)
tables <- lapply(names(groups), function(g) {
  d <- f[groups[[g]], ]
  do.call(rbind, lapply(split(d, list(d$Series, d$Model), drop = TRUE), function(z) {
    data.frame(Group = g, Model = z$Model[1L], Series = z$Series[1L], Origins = length(unique(z$Origin)),
               Cells = nrow(z), MAPE = mean(z$APE, na.rm = TRUE), MAE = mean(abs(z$Error)),
               MASE = mean(abs(z$Error) / z$Scale), Bias = mean(z$Error))
  }))
})
scores <- do.call(rbind, tables)
write.csv(scores, file.path(out, "direct_scores.csv"), row.names = FALSE)
write.csv(f, file.path(out, "direct_forecasts.csv"), row.names = FALSE)
write.csv(data.frame(Fits = fit_count, Origins = length(origins), End = tail(q, 1L), Holdout_Used = FALSE),
          file.path(out, "direct_run.csv"), row.names = FALSE)
best <- subset(scores, Series == "PPNR" & Group == "All 20")
print(best[order(best$MAPE), c("Model", "MAPE", "MAE", "MASE", "Bias")], digits = 5, row.names = FALSE)

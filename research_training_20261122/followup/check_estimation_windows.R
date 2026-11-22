# Matched-origin sensitivity. The GDP/credit/labor and SPF forecast paths
# and expense-share rule remain the same. Vary the firm estimation window.
source("research_training_20261122/followup/origin_model.R")
windows <- c(24L, 28L, 32L)
origins <- 34:53
actual_ppnr <- with(bank, II - IE + NIR - NIE)
scores <- function(d) {
  by_model <- split(d, d$Window)
  do.call(rbind, lapply(by_model, function(x) {
    data.frame(Window = x$Window[1L], Component = x$Component[1L], Origins = length(unique(x$Origin)),
               Cells = nrow(x), MAPE = mean(x$APE), MAE = mean(x$AE))
  }))
}
forecasts <- do.call(rbind, lapply(windows, function(w) {
  do.call(rbind, lapply(origins, function(o) {
    future <- o + 1:9
    f <- precompute(o, date[future], window = w)$Forecast
    p <- c(as.list(f[names(bank)]), list(PPNR = with(f, II - IE + NIR - NIE)))
    a <- c(as.list(bank[future, ]), list(PPNR = actual_ppnr[future]))
    do.call(rbind, lapply(names(p), function(k) {
      error <- p[[k]] - a[[k]]
      data.frame(Window = w, Origin = q[o], Target = q[future], Lead = 1:9, Component = k,
                 Forecast = p[[k]], Actual = a[[k]], AE = abs(error), APE = 100 * abs(error / a[[k]]))
    }))
  }))
}))
stopifnot(max(forecasts$Target) == "2024 Q2", all(is.finite(forecasts$Forecast)))
scopes <- list("All 20" = forecasts, "All 20 Q7–9" = subset(forecasts, Lead >= 7),
               "Late seven" = subset(forecasts, Origin >= "2020 Q3"),
               "Late seven Q7–9" = subset(forecasts, Origin >= "2020 Q3" & Lead >= 7))
summary <- do.call(rbind, lapply(names(scopes), function(name) {
  x <- scopes[[name]]
  do.call(rbind, lapply(split(x, x$Component), function(d) cbind(Scope = name, scores(d))))
}))
write.csv(summary, file.path(out, "firm_window_sensitivity.csv"), row.names = FALSE)
write.csv(forecasts, file.path(out, "firm_window_forecasts.csv"), row.names = FALSE)
print(subset(summary, Component == "PPNR"), digits = 5, row.names = FALSE)

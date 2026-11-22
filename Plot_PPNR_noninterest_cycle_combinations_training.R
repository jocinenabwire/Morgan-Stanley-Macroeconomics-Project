# Plot the fixed double-late training candidates against the current references.
folder <- file.path("results", "ppnr_noninterest_cycle_combinations_training")
scores <- read.csv(file.path(folder, "component_scores.csv"))
candidates <- read.csv(file.path(folder, "selected_candidates.csv"))
choices <- unique(subset(candidates, Selection == "All 20, late 2x")[c("Component", "Model")])
scopes <- c("All 20", "Later seven", "Later seven Q7–9")
refs <- c(NIR = "Eight-quarter revenue blend", NIE = "Legacy VAR")
titles <- c(NIR = "Non-interest income", NIE = "Non-interest expense")
drivers <- c(NIR = "Added credit tightness, vacancies and wage growth",
             NIE = "Added GDP growth, payroll gap and wage growth")
ink <- "#192D42"
muted <- "#53687A"
gray <- "#8796A8"
blue <- "#2475A2"
grid <- "#E4EBF1"
plot_comparison <- function() {
  old <- par(mfrow = c(1, 2), oma = c(4.9, .55, 4.5, .55),
             mar = c(4.5, 4, 3.5, 1.05), las = 1)
  on.exit(par(old))
  for (component in names(refs)) {
    model <- choices$Model[choices$Component == component]
    view <- subset(scores, Component == component & Model %in% c(refs[[component]], model))
    f <- function(m) {
      a <- subset(view, Model == m)
      a$MAPE[match(scopes, a$Scope)]
    }
    values <- rbind(f(refs[[component]]), f(model))
    stopifnot(all(is.finite(values)), length(model) == 1L)
    x <- barplot(values, beside = TRUE, plot = FALSE)
    ymax <- if (component == "NIR") 16 else 11
    plot(x, values, type = "n", xlim = range(x) + c(-.7, .7), ylim = c(0, ymax),
         bty = "n", axes = FALSE, xlab = "", ylab = "", yaxs = "i")
    abline(h = axTicks(2), col = grid)
    rect(x - .38, 0, x + .38, values, col = c(gray, blue), border = NA)
    text(x, values, sprintf("%.2f%%", values), pos = 3, offset = .33, cex = .8, col = ink)
    axis(1, at = colMeans(x), labels = c("All 20\norigins", "Later 7\norigins", "Later 7\nquarters 7–9"),
         lwd = 0, cex.axis = .85, col.axis = muted)
    axis(2, lwd = 0, cex.axis = .85, col.axis = muted)
    mtext("Component MAPE (%)", 2, line = 2.45, las = 0, col = muted, cex = .83)
    title(titles[[component]], adj = 0, line = 1.75, col.main = ink)
    mtext(drivers[[component]], 3, line = .47, adj = 0, col = muted, cex = .83)
    legend("topright", c(refs[[component]], "With cycle indicators"),
           fill = c(gray, blue), border = NA, bty = "n", cex = .76, ncol = 2, text.col = ink)
  }
  mtext("Do cycle indicators improve the non-interest forecasts?", 3, outer = TRUE,
        adj = .011, line = 2.3, font = 2, col = ink, cex = 1.45)
  mtext("Nine-quarter rolling backtests on training data  ·  Same model across all bars within each panel",
        3, outer = TRUE, adj = .011, line = .75, col = muted, cex = .84)
  mtext("Models were selected on all 20 origins with double weight on the last seven. The bars use equal weights within each displayed sample.",
        1, outer = TRUE, adj = .011, line = 1.7, col = muted, cex = .78)
  mtext("The later seven contributed to selection. A separate chronological selection check assesses whether the improvements carry forward.",
        1, outer = TRUE, adj = .011, line = .48, col = muted, cex = .78)
}
png(file.path(folder, "noninterest_cycle_comparison.png"), width = 2050, height = 920, res = 154, bg = "white")
tryCatch(plot_comparison(), finally = dev.off())
if (interactive()) plot_comparison()

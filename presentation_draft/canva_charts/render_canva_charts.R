# Run from the project root. The charts use saved results and never fit a model.
library(ggplot2)
library(patchwork)

output <- "presentation_draft/canva_charts"
for (folder in c("slides", "transparent")) dir.create(file.path(output, folder), showWarnings = FALSE)
read_result <- function(path) read.csv(file.path("results", path))
read_followup <- function(path) read.csv(file.path("research_training_20261122/followup", path))

ivory <- "#FAF7F0"
brown <- "#331B0D"
olive <- "#8C7753"
sand <- "#E3CAAB"
stone <- "#D1C9BA"
muted <- "#665644"
grid_color <- "#E5DBCD"
font <- "Helvetica Neue"
plot_theme <- theme_minimal(base_family = font, base_size = 18) +
  theme(text = element_text(colour = brown),
        plot.background = element_rect(fill = "transparent", colour = NA),
        panel.background = element_rect(fill = "transparent", colour = NA),
        legend.background = element_rect(fill = "transparent", colour = NA),
        legend.key = element_rect(fill = "transparent", colour = NA),
        plot.title = element_text(size = 23, face = "bold", margin = margin(b = 13)),
        panel.grid.minor = element_blank(),
        panel.grid.major.x = element_blank(),
        panel.grid.major.y = element_line(colour = grid_color, linewidth = .45),
        axis.text = element_text(colour = muted, size = 16),
        axis.title = element_text(colour = muted, size = 16),
        axis.title.x = element_text(margin = margin(t = 12)),
        axis.title.y = element_text(margin = margin(r = 12)),
        legend.position = "top",
        legend.justification = "left",
        legend.text = element_text(size = 17, colour = brown),
        legend.key.width = grid::unit(.64, "in"),
        legend.margin = margin(0, 0, 4, 0),
        legend.box.spacing = grid::unit(2, "pt"),
        plot.margin = margin(8, 22, 14, 5))
theme_set(plot_theme)
percent <- function(x) paste0(x, "%")
quarters <- scale_x_continuous(breaks = 1:9)
split_charts <- function(a, b, widths = c(1, 1)) wrap_plots(a, b, ncol = 2, widths = widths)

slide <- function(id, section, title, subtitle, chart, footer) {
  path <- function(folder) file.path(output, folder, paste0(id, ".png"))
  ragg::agg_png(path("slides"), width = 1920, height = 1080, res = 144, background = ivory)
  grid::grid.newpage()
  label <- function(copy, y, size, color, face = "plain") {
    grid::grid.text(copy, x = .056, y = y, just = c("left", "center"),
                    gp = grid::gpar(fontfamily = font, fontsize = size, col = color, fontface = face))
  }
  label(section, .925, 13, olive, "bold")
  label(title, .861, 34, brown)
  label(subtitle, .804, 15, muted)
  print(chart, newpage = FALSE, vp = grid::viewport(x = .502, y = .431, width = .889, height = .674))
  label(footer, .057, 12.5, muted)
  invisible(dev.off())
  ragg::agg_png(path("transparent"), width = 1707, height = 728, res = 144, background = "transparent")
  print(chart)
  invisible(dev.off())
}

line_chart <- function(data, x, y, colors, types, x_label, y_label, title = NULL) {
  stopifnot(all(unique(data$Series) %in% names(colors)), all(unique(data$Series) %in% names(types)))
  data$Series <- factor(data$Series, levels = names(colors))
  ggplot(data, aes(x = .data[[x]], y = .data[[y]], colour = Series, linetype = Series)) +
    geom_line(linewidth = 1.2) + geom_point(size = 2.2, show.legend = FALSE) +
    scale_colour_manual(values = colors) + scale_linetype_manual(values = types) +
    guides(colour = guide_legend(nrow = 1), linetype = guide_legend(nrow = 1)) +
    labs(x = x_label, y = y_label, colour = NULL, linetype = NULL, title = title)
}
mape <- function(predicted, actual) mean(100 * abs(predicted / actual - 1))
path_rows <- function(d, x, actual, items) do.call(rbind, lapply(names(items), function(label) {
  data.frame(X = d[[x]], Y = d[[items[[label]]]], Series = label,
             Actual = d[[actual]])
}))
color_compare <- c("Repeat last PPNR" = "#A39275", "Hybrid" = olive)
type_compare <- c("Repeat last PPNR" = "dashed", "Hybrid" = "solid")

# 01 - Calendar context, with origins distinct from dates on which forecasts score.
rates <- read.csv("data_splits/training_macro/FEDFUNDS_2017_2024Q2_monthly.csv")
rates$Date <- as.Date(rates$observation_date)
stopifnot(max(rates$Date) == as.Date("2024-06-01"), nrow(rates) == 90)
plot <- ggplot(rates, aes(Date, FEDFUNDS)) +
  annotate("rect", xmin = as.Date("2020-07-01"), xmax = as.Date("2022-03-31"),
           ymin = -Inf, ymax = Inf, fill = sand, alpha = .53) +
  annotate("text", x = as.Date("2021-05-01"), y = 4.75,
           label = "Seven later\nforecast starts", colour = muted, family = font, size = 6.3, lineheight = .96) +
  geom_line(colour = brown, linewidth = 1.5) +
  annotate("text", x = as.Date("2018-02-01"), y = 2.8, label = "Earlier hiking cycle",
           colour = muted, family = font, size = 6) +
  annotate("text", x = as.Date("2023-10-01"), y = 5.9, label = "2022–23 hiking cycle",
           colour = muted, family = font, size = 6) +
  scale_x_date(date_breaks = "1 year", date_labels = "%Y") +
  scale_y_continuous(breaks = 0:6, labels = percent, limits = c(0, 6.2)) +
  labs(x = NULL, y = "Effective federal funds rate")
slide("01_rate_cycles", "MARKET CONTEXT", "The training data cover two rate cycles",
      "We checked the later seven forecast starts separately to see how well models handled the sharp tightening.",
      plot, "Monthly effective federal funds rate, January 2017–June 2024. Shading marks forecast starts from 2020 Q3 to 2022 Q1.")

# 02 - Relative MAPE captures the comparison without squeezing the smaller series.
component <- read_result("ppnr_component_repeat_training/component_repeat_comparison.csv")
component <- subset(component, Scope == "Late seven, H1–9" & Model == "Direct NII macro + compact" & Component != "PPNR")
label_names <- c(II = "Interest income", IE = "Interest expense", NII = "Net interest income",
                 NIR = "Non-interest income", NIE = "Non-interest expense")
stopifnot(nrow(component) == 5)
component$Relative <- 100 * component$Model_MAPE / component$Last_MAPE
component$Name <- factor(label_names[component$Component], levels = rev(unname(label_names)))
component$Improves <- component$Relative <= 100
plot <- ggplot(component, aes(Relative, Name, fill = Improves)) +
  geom_col(width = .53) +
  geom_vline(xintercept = 100, colour = muted, linetype = "longdash", linewidth = .7) +
  geom_text(aes(x = Relative + ifelse(Improves, -2.5, 3),
                label = sprintf("%.0f%%", Relative), hjust = ifelse(Improves, 1, 0),
                colour = Improves), family = font, size = 6.1) +
  scale_colour_manual(values = c("TRUE" = ivory, "FALSE" = brown), guide = "none") +
  scale_fill_manual(values = c("TRUE" = olive, "FALSE" = sand), guide = "none") +
  scale_x_continuous(breaks = c(0, 50, 100, 150, 200), labels = percent, limits = c(0, 225)) +
  labs(x = "Model MAPE as a share of repeat-last MAPE", y = NULL) +
  theme(panel.grid.major.y = element_blank(), panel.grid.major.x = element_line(colour = grid_color, linewidth = .4))
slide("02_component_benchmarks", "MODEL SELECTION", "Repeating net interest beat the rate model",
      "The compact equations had a small edge on non-interest income and expense.",
      plot, "Seven later training starts, quarters 1–9. The dashed line marks 100% of each component’s repeat-last error.")

# 03 - A paired training comparison for the exact hybrid subsequently tested.
train <- read_result("ppnr_component_repeat_training/assembled_model_forecasts.csv")
train_slice <- function(d, label) {
  a <- subset(d, Strategy == "Repeat last PPNR")
  b <- subset(d, Strategy == "Repeat both interest lines + compact non-interest")
  stopifnot(nrow(a) == nrow(b), identical(a$Actual_PPNR, b$Actual_PPNR))
  path <- rbind(data.frame(Lead = a$Lead, Series = "Repeat last PPNR", Error = 100 * abs(a$Forecast_PPNR / a$Actual_PPNR - 1)),
                data.frame(Lead = b$Lead, Series = "Hybrid", Error = 100 * abs(b$Forecast_PPNR / b$Actual_PPNR - 1)))
  line_chart(aggregate(Error ~ Lead + Series, path, mean), "Lead", "Error", color_compare, type_compare,
             "Quarters ahead", "PPNR MAPE", label) + quarters +
    scale_y_continuous(labels = percent, limits = c(0, 55), breaks = seq(0, 50, 10)) +
    geom_hline(yintercept = 25, linetype = "dotted", colour = olive, linewidth = .65)
}
early_plot <- train_slice(train, "All 20 starts")
late_plot <- train_slice(subset(train, Origin >= "2020 Q3"), "Seven later starts")
slide("03_hybrid_training", "HISTORICAL BACKTEST", "The hybrid’s gains came on the later starts",
      "On the later seven starts, hybrid MAPE was 23.66% versus 34.20% for repeat last.",
      split_charts(early_plot, late_plot),
      "The hybrid repeats both interest lines and forecasts the two non-interest lines. The dotted line marks 25%.")

# 04 - One complete holdout path and five individually scored shorter paths.
holdout <- read_result("ppnr_repeat_interest_holdout/forecasts.csv")
scores <- read_result("ppnr_repeat_interest_holdout/path_scores.csv")
h <- subset(holdout, Forecast_Length == 9L)
stopifnot(nrow(h) == 9L, all(scores$Quarters == 9:4),
          abs(mape(h$Forecast_PPNR, h$Actual_PPNR) - scores$Hybrid_MAPE[1]) < 1e-9)
a <- path_rows(h, "Lead", "Actual_PPNR",
               c("Actual FR Y-9C" = "Actual_PPNR", "Hybrid" = "Forecast_PPNR", "Repeat last" = "Repeat_Last_PPNR"))
plot_a <- line_chart(a, "X", "Y", c("Actual FR Y-9C" = brown, "Hybrid" = olive, "Repeat last" = "#A39275"),
                     c("Actual FR Y-9C" = "solid", "Hybrid" = "solid", "Repeat last" = "dashed"),
                     NULL, "PPNR (USD bn)", "Nine-quarter forecast from 2024 Q2") +
  scale_x_continuous(breaks = c(1,3,5,7,9), labels = h$Target[c(1,3,5,7,9)]) +
  scale_y_continuous(breaks = 3:8, limits = c(2.75,8)) +
  theme(legend.text = element_text(size = 15), legend.key.width = grid::unit(.44, "in"))
points <- rbind(data.frame(Length = scores$Quarters, Series = "Hybrid", Error = scores$Hybrid_MAPE),
                data.frame(Length = scores$Quarters, Series = "Repeat last PPNR", Error = scores$Repeat_Last_MAPE))
points$Series <- factor(points$Series, levels = names(color_compare))
plot_b <- ggplot(points, aes(Length, Error, colour = Series, shape = Series)) +
  geom_point(size = 4.1, position = position_dodge(.28)) +
  geom_hline(yintercept = 25, colour = olive, linetype = "dotted", linewidth = .65) +
  scale_colour_manual(values = color_compare) + scale_shape_manual(values = c(1, 16)) +
  scale_x_reverse(breaks = 9:4) + scale_y_continuous(labels = percent, limits = c(0, 48)) +
  labs(title = "Six holdout paths", x = "Forecast length (quarters)", y = "PPNR MAPE",
       colour = NULL, shape = NULL) +
  theme(legend.text = element_text(size = 15), legend.key.width = grid::unit(.42, "in"))
slide("04_hybrid_holdout", "HOLDOUT", "The hybrid missed the rebound",
      sprintf("The full nine-quarter path had %.2f%% MAPE versus %.2f%% for repeat last.", scores$Hybrid_MAPE[1], scores$Repeat_Last_MAPE[1]),
      split_charts(plot_a, plot_b, c(1.08, 1)),
      "Each shorter path starts one quarter later and ends at 2026 Q3. The dots show individual MAPEs. The dotted line marks 25%.")

# 05 - Gross non-interest paths are easier to compare in dollars.
make_component <- function(field, title) {
  d <- path_rows(h, "Lead", paste0("Actual_", field), setNames(
    paste0(c("Actual_", "Forecast_"), field), c("Actual FR Y-9C", "Hybrid")))
  line_chart(d, "X", "Y", c("Actual FR Y-9C" = brown, "Hybrid" = olive),
             c("Actual FR Y-9C" = "solid", "Hybrid" = "dashed"), NULL, "USD bn", title) +
    scale_x_continuous(breaks = c(1,3,5,7,9), labels = h$Target[c(1,3,5,7,9)])
}
slide("05_holdout_components", "HOLDOUT DIAGNOSIS", "Non-interest revenue drove the miss",
      "The hybrid forecast moved little as reported non-interest revenue rose.",
      split_charts(make_component("NIR", "Non-interest income"), make_component("NIE", "Non-interest expense")),
      "FR Y-9C actuals and the nine-quarter forecast from 2024 Q2. The hybrid carries forward both gross interest lines.")

# 06 - The original split revenue stress model, with the Fed shown only where its total is published.
stress <- read_result("ppnr_fed_2026/quarterly_ppnr.csv")
fed <- read_result("ppnr_fed_2026/fed_table_a20.csv")
stopifnot(nrow(fed) == 1)
stress <- subset(stress, Bridge == "2025 baseline bridge" & Model == "Split trading, fees and costs")
stress$Lead <- ave(seq_len(nrow(stress)), stress$Scenario, FUN = seq_along)
stress$Series <- stress$Scenario
stress_cols <- c("Baseline" = olive, "Severely adverse" = brown)
stress_types <- c("Baseline" = "dashed", "Severely adverse" = "solid")
quarterly <- line_chart(stress, "Lead", "PPNR", stress_cols, stress_types,
                        "Quarters ahead", "PPNR (USD bn)", "Quarterly model paths") + quarters
cumulative <- line_chart(stress, "Lead", "Cumulative_PPNR", stress_cols, stress_types,
                          "Quarters ahead", "PPNR (USD bn)", "Cumulative model paths") +
  quarters + expand_limits(y = c(0, 47)) +
  annotate("point", x = 9, y = fed$PPNR, shape = 23, size = 4.6, fill = sand, colour = brown) +
  annotate("text", x = 8.69, y = fed$PPNR + 1.4, hjust = 1,
           label = sprintf("Fed $%.1fbn", fed$PPNR), family = font, size = 5.7, colour = brown)
slide("06_fed_stress_paths", "2026 FED SCENARIOS", "The severe path takes PPNR to $28.5bn",
      "Our split trading, fees and costs model projects $33.8bn under the baseline over nine quarters.",
      split_charts(quarterly, cumulative),
      "Final domestic scenarios, 2026 Q1–2028 Q1. Firm inputs start at 2024 Q2. Fed result from Table A.20.")

# 07 - A signed bridge from project to supervisory PPNR. Expense enters with a minus sign.
gap <- read_result("ppnr_fed_2026/comparison_to_fed.csv")
p <- subset(gap, Model == "Split trading, fees and costs")
delta <- c(fed$NII - p$NII, fed$NIR - p$NIR, p$NIE - fed$NIE)
stopifnot(abs(p$PPNR + sum(delta) - fed$PPNR) < 1e-9)
end <- c(p$PPNR, p$PPNR + cumsum(delta), fed$PPNR)
start <- c(0, head(end, 3), 0)
bridge <- data.frame(X = 1:5, Ymin = pmin(start, end), Ymax = pmax(start, end),
                     Fill = c("Total", "Increase", "Increase", "Decrease", "Total"),
                     Label = c(sprintf("$%.1f", p$PPNR), sprintf("%+.1f", delta), sprintf("$%.1f", fed$PPNR)))
plot <- ggplot(bridge, aes(X, fill = Fill)) +
  geom_segment(data = data.frame(X = 1:4, Y = end[1:4]), aes(x = X + .32, xend = X + .68, y = Y, yend = Y),
               inherit.aes = FALSE, colour = olive, linewidth = .58) +
  geom_rect(aes(xmin = X - .32, xmax = X + .32, ymin = Ymin, ymax = Ymax)) +
  geom_text(aes(y = Ymax + 2.1, label = Label), colour = brown, family = font, size = 6.7) +
  scale_fill_manual(values = c(Total = brown, Increase = olive, Decrease = sand), guide = "none") +
  scale_x_continuous(breaks = 1:5, labels = c("Project PPNR", "Net interest\nincome", "Non-interest\nincome",
                                             "Higher non-interest\nexpense", "Fed PPNR")) +
  scale_y_continuous(limits = c(0, 68), breaks = seq(0, 60, 15)) +
  labs(x = NULL, y = "USD bn, nine-quarter total")
slide("07_fed_ppnr_gap", "2026 FED SCENARIOS", "Net interest is the largest gap versus the Fed",
      "The Fed projects $44.9bn of net interest income. Our split model projects $21.0bn.",
      plot, "Bridge from our severely adverse split-model result to the Fed’s Table A.20. Higher expense reduces PPNR.")

# 08 - GDP-gap insight on the complete training sample and the later subset.
gdp <- read_result("ppnr_frozen_nir_gdp_gap/forecasts.csv")
gdp <- subset(gdp, GDP_Path == "Projected" & Model %in% c("Eight-quarter blend", "2% trend gap year-on-year change"))
gdp$Series <- ifelse(gdp$Model == "Eight-quarter blend", "Eight-quarter blend", "GDP gap change")
gdp_line <- function(d, name) {
  stat <- aggregate(APE ~ Lead + Series, d, mean)
  line_chart(stat, "Lead", "APE", c("Eight-quarter blend" = olive, "GDP gap change" = brown),
             c("Eight-quarter blend" = "dashed", "GDP gap change" = "solid"),
             "Quarters ahead", "Non-interest income MAPE", name) +
    quarters + scale_y_continuous(labels = percent, limits = c(0, 20), breaks = c(0, 5, 10, 15, 20))
}
slide("08_gdp_gap_revenue", "REVENUE RESEARCH", "The GDP gap improved revenue forecasts on training",
      "Across all 20 starts, non-interest income MAPE fell from 13.54% to 11.21%.",
      split_charts(gdp_line(gdp, "All 20 starts"), gdp_line(subset(gdp, Origin >= "2020 Q3"), "Seven later starts")),
      "GDP gap is measured around a 2% trend. The forecast uses its year-on-year change. On later starts the two average errors were nearly equal.")

# 09 - The archived-input model is a later, separate candidate with no holdout score.
archived <- read_followup("alfred_control_forecasts.csv")
locked <- subset(archived, Model == "As-of credit and labor")
ref <- subset(archived, Model == "Revised credit and labor")
naive <- subset(train, Strategy == "Repeat last PPNR")
stopifnot(nrow(locked) == 180L, nrow(ref) == 180L,
          abs(mape(locked$PPNR, locked$PPNR_actual) - 19.1557144742054) < 1e-9)
check <- rbind(
  data.frame(Origin = locked$Origin, Lead = locked$Lead, Series = "Archived credit and labor", APE = 100 * abs(locked$PPNR / locked$PPNR_actual - 1)),
  data.frame(Origin = ref$Origin, Lead = ref$Lead, Series = "Revised credit and labor", APE = 100 * abs(ref$PPNR / ref$PPNR_actual - 1)),
  data.frame(Origin = naive$Origin, Lead = naive$Lead, Series = "Repeat last PPNR", APE = 100 * abs(naive$Forecast_PPNR / naive$Actual_PPNR - 1)))
compare <- function(d, title) {
  line_chart(aggregate(APE ~ Lead + Series, d, mean), "Lead", "APE",
            c("Repeat last PPNR" = "#A39275", "Revised credit and labor" = olive, "Archived credit and labor" = brown),
            c("Repeat last PPNR" = "dashed", "Revised credit and labor" = "dotted", "Archived credit and labor" = "solid"),
            "Quarters ahead", "PPNR MAPE", title) + quarters +
    scale_y_continuous(labels = percent, limits = c(0, 55)) +
    geom_hline(yintercept = 25, colour = olive, linewidth = .65, linetype = "dotted") +
    guides(colour = guide_legend(nrow = 2, byrow = TRUE), linetype = guide_legend(nrow = 2, byrow = TRUE)) +
    theme(legend.text = element_text(size = 14), legend.key.width = grid::unit(.42, "in"))
}
slide("09_archived_macro_challenger", "FORECAST RESEARCH", "Archived macro data lowered training error",
      "The new candidate reached 19.16% across all starts. At quarter nine on the later starts it was still at 28.54%.",
      split_charts(compare(check, "All 20 starts"), compare(subset(check, Origin >= "2020 Q3"), "Seven later starts")),
      "Both models use archived GDP. The dotted horizontal line marks 25%. Holdout evaluation for this candidate is pending.")

# 10 - Scenario channel attribution for the later candidate, separate from the split model.
channels <- read_followup("fed_2026_channel_contributions.csv")
stopifnot(nrow(channels) == 7, abs(sum(channels$PPNR) + 31.739614956) < .001)
channels$Channel <- reorder(channels$Channel, -channels$PPNR)
plot <- ggplot(channels, aes(PPNR, Channel, fill = PPNR < 0)) +
  geom_col(width = .60) +
  geom_vline(xintercept = 0, linewidth = .65, colour = muted) +
  geom_text(aes(label = sprintf("%+.2f", PPNR), x = PPNR + ifelse(PPNR < 0, -.23, .23),
                hjust = ifelse(PPNR < 0, 1, 0)), family = font, size = 6, colour = brown) +
  scale_fill_manual(values = c("TRUE" = olive, "FALSE" = sand), guide = "none") +
  scale_x_continuous(limits = c(-17.5, 4.4), breaks = c(-15,-10,-5,0,4)) +
  labs(x = "Contribution to nine-quarter PPNR (USD bn)", y = NULL) +
  theme(panel.grid.major.y = element_blank(), panel.grid.major.x = element_line(colour = grid_color, linewidth = .4))
slide("10_stress_drivers", "STRESS RESEARCH", "Equity prices and credit drive the stress result",
      "Linking credit and labor to the Fed’s scenario takes the newer model’s severe PPNR from $13.24bn to –$0.41bn.",
      plot, "Effects add to the $31.74bn baseline-to-severe drop in the linked model. Each effect is averaged across shock orderings.")

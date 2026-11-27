# In RStudio: source("Plot_PPNR_focused_training.R") from the project root.
# Run Run_PPNR_focused_training.R first to generate the underlying results.
output_dir <- file.path("results", "ppnr_focused_training")
scores <- read.csv(file.path(output_dir, "ppnr_scores_by_horizon.csv"))
methods <- c("Last observed PPNR", "Old selected OLS (AR1 inputs)",
             "Best guarded mix (all origins)", "Frozen mix (early origins)")
all <- scores[scores$Scope=="All" & scores$Model %in% methods[1:3], ]
later <- scores[scores$Scope=="Later" & scores$Model %in% methods[c(1,2,4)], ]
all$Comparison <- "All 20 origins"
later$Comparison <- "Seven later origins"
chart_data <- rbind(all, later)
chart_data$Comparison <- factor(chart_data$Comparison, levels=c("All 20 origins", "Seven later origins"))
labels <- c("Repeat last PPNR", "Previous OLS", "New mix")
chart_data$Series <- ifelse(chart_data$Model==methods[1],labels[1],
                            ifelse(chart_data$Model==methods[2],labels[2],labels[3]))
chart_data$Series <- factor(chart_data$Series, levels=labels)
suppressPackageStartupMessages(library(ggplot2))

chart <- ggplot(chart_data, aes(Horizon, MAPE, color=Series, linetype=Series)) +
  geom_hline(yintercept=25, color="#9B7C5E", linewidth=.55) +
  geom_line(linewidth=1.02) +
  geom_point(size=2.2) +
  facet_wrap(~Comparison) +
  scale_x_continuous(breaks=1:9) +
  scale_y_continuous(limits=c(0,NA), expand=expansion(mult=c(0,.085))) +
  scale_color_manual(values=setNames(c("#28364B","#BB561B","#17795B"),labels)) +
  scale_linetype_manual(values=setNames(c("dashed","solid","solid"),labels)) +
  labs(title="How the new PPNR mixes compare with the benchmark",
       subtitle="Morgan Stanley  •  training only  •  32-quarter estimation windows",
       y="PPNR MAPE (%)",x="Quarters ahead",color=NULL,linetype=NULL,
       caption=paste("Left: the new mix was chosen using all 20 origins. Right: the mix was fixed using five earlier origins whose",
                     "nine-quarter outcomes were complete before the later forecasts began. Thin horizontal line: 25% MAPE.",sep="\n")) +
  theme_minimal(base_size=13) +
  theme(plot.title=element_text(face="bold", size=22, color="#1A2636"),
        plot.subtitle=element_text(color="#455569", margin=margin(b=10)),
        panel.grid.minor=element_blank(),panel.grid.major.x=element_blank(),
        legend.position="bottom",strip.text=element_text(face="bold",size=13),
        panel.spacing=grid::unit(15,"pt"),
        plot.caption=element_text(hjust=0,size=9.5,color="#455569"),
        plot.margin=margin(15,15,10,15))
if (interactive()) print(chart)
ggsave(file.path(output_dir, "ppnr_focused_comparison.png"),chart,width=11,height=5.6,dpi=180,bg="white")


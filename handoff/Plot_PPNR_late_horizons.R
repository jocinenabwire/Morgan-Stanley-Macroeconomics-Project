# Run Run_PPNR_late_horizons.R first. Source this script in RStudio.
suppressPackageStartupMessages(library(ggplot2))
output_dir <- file.path("results","ppnr_late_horizon_training")
x <- read.csv(file.path(output_dir,"scores_by_horizon.csv"))
choose <- c("Repeat last PPNR", "Expense only, all-origin choice",
            "Paired interest, all-origin choice", "Expense only, fixed early",
            "Paired interest, fixed early")
all <- x[x$Scope=="All" & x$Model %in% choose[1:3] & x$Horizon>=7, ]
later <- x[x$Scope=="Later" & x$Model %in% choose[c(1,4,5)] & x$Horizon>=7, ]
all$Panel <- "All 20 training origins"
later$Panel <- "Seven later training origins"
d <- rbind(all,later)
d$Panel <- factor(d$Panel,levels=c("All 20 training origins","Seven later training origins"))
labels <- c("Repeat last PPNR","Expense only","Income and expense")
d$Method <- ifelse(d$Model==choose[1],labels[1],
                   ifelse(startsWith(d$Model,"Expense only"),labels[2],labels[3]))
d$Method <- factor(d$Method,levels=labels)
figure <- ggplot(d,aes(factor(Horizon),PPNR_MAPE,fill=Method))+
  geom_col(width=.74,position=position_dodge(width=.79))+
  geom_hline(yintercept=25,colour="#927B69",linewidth=.65)+
  facet_wrap(~Panel)+
  scale_fill_manual(values=setNames(c("#28364B","#17795B","#AC531F"),labels))+
  scale_y_continuous(expand=expansion(mult=c(0,.08)))+
  labs(title="Can simpler interest models improve quarters 7–9?",
       subtitle="Morgan Stanley PPNR  |  Training data only  |  32-quarter fits",
       x="Quarters ahead",y="PPNR MAPE (%)",fill=NULL,
       caption=paste("Left: model choices use all 20 origins. Right: choices were fixed using five earlier origins.",
                     "The fixed-early expense model and the benchmark give identical forecasts. Line: 25% MAPE.",sep="\n"))+
  theme_minimal(base_size=13)+
  theme(plot.title=element_text(face="bold",size=22,colour="#1A2636"),
        plot.subtitle=element_text(colour="#455569",margin=margin(b=10)),
        strip.text=element_text(face="bold",size=13),
        panel.grid.minor=element_blank(),panel.grid.major.x=element_blank(),
        legend.position="bottom",panel.spacing=grid::unit(15,"pt"),
        plot.caption=element_text(hjust=0,size=9.5,colour="#455569"),
        plot.margin=margin(15,15,12,15))
if (interactive()) print(figure)
ggsave(file.path(output_dir,"ppnr_quarters_7_to_9.png"),figure,width=11,height=5.5,dpi=175,bg="white")


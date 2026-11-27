# Source in RStudio after running Run_PPNR_Fed2025_scenario.R.
suppressPackageStartupMessages(library(ggplot2))
output_dir <- file.path("results","ppnr_fed_2025_severely_adverse")
forecast <- read.csv(file.path(output_dir,"quarterly_scenario_ppnr.csv"))
dates <- unique(forecast$Quarter)
forecast$Index <- match(forecast$Quarter,dates)
labels <- c("Severely adverse","Fed baseline")
forecast$Scenario <- factor(forecast$Scenario,levels=labels)
make_panel <- function(field,label) {
  data.frame(forecast[c("Scenario","Quarter","Index")],Value=forecast[[field]],Panel=label)
}
d <- rbind(make_panel("PPNR","Quarterly PPNR"),
           make_panel("Cumulative_PPNR","Cumulative PPNR"))
d$Panel <- factor(d$Panel,levels=c("Quarterly PPNR","Cumulative PPNR"))
ending <- d[d$Index==9L,]
ending$Label <- sprintf("$%.2fbn",ending$Value)
colors <- setNames(c("#A23F2F","#344A65"),labels)
line_types <- setNames(c("solid","dashed"),labels)
figure <- ggplot(d,aes(Index,Value,colour=Scenario,linetype=Scenario))+
  geom_line(linewidth=1.03)+geom_point(size=2.25)+
  geom_text(data=ending,aes(label=Label),nudge_x=.19,hjust=0,size=3.6,
            show.legend=FALSE,fontface="bold")+
  facet_wrap(~Panel,ncol=1,scales="free_y")+
  scale_x_continuous(breaks=1:9,labels=dates,limits=c(1,10.05),
                     expand=expansion(mult=c(.018,.008)))+
  scale_y_continuous(limits=c(0,NA),expand=expansion(mult=c(0,.09)))+
  scale_colour_manual(values=colors)+scale_linetype_manual(values=line_types)+
  labs(title="Morgan Stanley PPNR under the Fed’s 2025 stress scenario",
       subtitle="USD billions  |  2025 Q1–2027 Q1  |  Same fitted models under both Fed paths",
       x=NULL,y="USD billions",colour=NULL,linetype=NULL,
       caption=paste("Model estimates based on Y-9C training data through 2024 Q2 with balances held flat.",
                     "The two projected bridge quarters in 2024 are excluded from the cumulative total.",sep="\n"))+
  theme_minimal(base_size=13)+
  theme(plot.title=element_text(face="bold",size=22,colour="#1A2636"),
        plot.subtitle=element_text(colour="#455569",margin=margin(b=10)),
        strip.text=element_text(face="bold",size=13,hjust=0),
        panel.grid.minor=element_blank(),panel.grid.major.x=element_blank(),
        legend.position="bottom",panel.spacing=grid::unit(12,"pt"),
        plot.caption=element_text(hjust=0,size=9.5,colour="#455569"),
        plot.margin=margin(15,15,12,15))
if (interactive()) print(figure)
ggsave(file.path(output_dir,"fed_2025_quarterly_and_cumulative_ppnr.png"),
       figure,width=11.5,height=7.5,dpi=175,bg="white")


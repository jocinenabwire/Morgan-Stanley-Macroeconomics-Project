# Compare public SEC quarterly totals with the regulatory training definition.
source("research_training_20261122/followup/origin_model.R")
sec <- read.csv(file.path(out, "sec_interest_bridge_inputs.csv"))
idx <- match(sec$Quarter, q)
stopifnot(!anyNA(idx), all(date[idx] <= as.Date("2024-06-30")))
lines <- names(bank)
report <- do.call(rbind, lapply(seq_len(nrow(sec)), function(i) {
  s <- unlist(sec[i, lines], use.names = TRUE)
  y <- unlist(bank[idx[i], lines], use.names = TRUE)
  summarize <- function(x) c(x, Net_interest = unname(x["II"] - x["IE"]),
      Net_revenue = unname(x["II"] - x["IE"] + x["NIR"]),
      PPNR = unname(x["II"] - x["IE"] + x["NIR"] - x["NIE"]))
  s <- summarize(s)
  y <- summarize(y)
  old <- s
  old[c("II", "IE")] <- old[c("II", "IE")] + sec$Gross_restatement[i]
  data.frame(Quarter = sec$Quarter[i], Line = names(s), SEC = as.numeric(s),
             SEC_before_gross_restatement = as.numeric(old), Y9C = as.numeric(y),
             Y9C_less_SEC = as.numeric(y - s), Source = sec$Source[i])
}))
stopifnot(max(abs(subset(report, Line == "PPNR")$Y9C -
                  train$PPNR[idx] / 1e6)) < 1e-9)
write.csv(report, file.path(out, "sec_interest_bridge.csv"), row.names = FALSE)
print(subset(report, Quarter == "2024 Q2")[1:6], digits = 4, row.names = FALSE)

# Morgan Stanley PPNR under the Fed's 2025 domestic macro scenarios.
# Run from the project root: Rscript --vanilla Run_PPNR_Fed2025_scenario.R
source("OLS_origin_predictors.R")
output_dir <- file.path("results","ppnr_fed_2025_severely_adverse")
window <- 32L

training <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv",check.names=FALSE)
date <- as.Date(training$Date)
year <- as.integer(format(date,"%Y"))
quarter <- 1L + (as.integer(format(date,"%m")) - 1L) %/% 3L
quarters <- paste(year,paste0("Q",quarter))
stopifnot(length(quarters)==62L, quarters[1L]=="2009 Q1",
          tail(quarters,1L)=="2024 Q2", all(diff(4L*year+quarter)==1L))

outcomes <- training[c("Total interest income","Total interest expense",
                       "Total noninterest income","Total noninterest expense")]/1e6
names(outcomes) <- c("II","IE","NIR","NIE")
ppnr <- function(z) z$II-z$IE+z$NIR-z$NIE
stopifnot(max(abs(ppnr(outcomes)-training$PPNR/1e6))<1e-10)
sources <- read_ppnr_origin_sources(quarters)
macro <- sources$Macroeconomic
balance <- sources$Balance
scenario_dates <- c(paste(2025,"Q",1:4,sep=" "),paste(2026,"Q",1:4,sep=" "),"2027 Q1")
scenario_dates <- sub(" Q "," Q",scenario_dates,fixed=TRUE)
bridge_dates <- c("2024 Q3","2024 Q4")
future_dates <- c(bridge_dates,scenario_dates)
macro_cols <- setdiff(names(macro),c("Scenario Name","Date"))
scenario_files <- c("Severely adverse"="fed_2025_severely_adverse_domestic.csv",
                    "Fed baseline"="fed_2025_baseline_domestic.csv")
scenario_names <- c("Severely adverse"="Supervisory Severely Adverse",
                    "Fed baseline"="Supervisory Baseline")
read_scenario <- function(label) {
  df <- read.csv(file.path(output_dir,scenario_files[[label]]),check.names=FALSE)
  stopifnot(all(df[["Scenario Name"]]==scenario_names[[label]]),!anyDuplicated(df$Date),
            all(macro_cols %in% names(df)))
  scenario <- df[match(scenario_dates,df$Date),,drop=FALSE]
  stopifnot(identical(scenario$Date,scenario_dates),
            all(is.finite(as.matrix(scenario[macro_cols]))))
  scenario
}
scenario_inputs <- setNames(lapply(names(scenario_files),read_scenario),names(scenario_files))

lag1 <- function(x) c(NA_real_,head(x,-1L))
diff1 <- function(x) c(NA_real_,diff(x))
growth <- function(x) ppnr_transform_predictor(x,"LogGrowth")
make_inputs <- function(mac,bal) {
  money <- function(k) bal[[k]]/1e6
  rate <- mac[["3-month Treasury rate"]]
  funding <- money("Repos")+money("Other borrowed money")+
    money("Interest-bearing domestic deposits")+money("Interest-bearing foreign deposits")
  data.frame(
    Rate_3M=lag1(rate),
    Loans=lag1(money("Loans held for investment")),
    Reverse_Repos=lag1(money("Reverse repos")),
    Balances_Growth=lag1(growth(money("Interest-bearing balances US"))),
    Funding_Exposure=rate*funding/100,
    Repos=money("Repos"),
    Subordinated_Debt=money("Subordinated debt"),
    Trading_Liabilities=money("Trading liabilities"),
    BBB_Yield=mac[["BBB corporate yield"]],
    Rate_Borrowing=rate*money("Other borrowed money"),
    Disposable_Growth=mac[["Real disposable income growth"]],
    Reverse_Repos_Change=diff1(money("Reverse repos")),
    Equity_Growth=growth(mac[["Dow Jones Total Stock Market Index (Level)"]]),
    Change_5Y=diff1(mac[["5-year Treasury yield"]]),
    Change_CPI=diff1(mac[["CPI inflation rate"]]),
    Foreign_Balances_Growth=growth(money("Interest-bearing balances foreign")),
    Loans_Change=diff1(money("Loans held for investment")),
    Trading_Assets_Change=diff1(money("Trading assets")),
    CRE_Change=diff1(mac[["Commercial Real Estate Price Index (Level)"]]),
    Foreign_Balances_Change=diff1(money("Interest-bearing balances foreign"))
  )
}

# Preserve the selected II, NIR and NIE formulas. The main IE formula is the
# one-predictor funding model. The previously selected IE formula is a sensitivity.
models <- list(
  II=list(Target="II",Transform="Level",Terms=c("Rate_3M","Loans","Reverse_Repos","Balances_Growth"),Lag=TRUE),
  IE=list(Target="IE",Transform="Level",Terms="Funding_Exposure",Lag=FALSE),
  NIR=list(Target="NIR",Transform="Difference",Terms=c("Disposable_Growth","Reverse_Repos_Change",
    "Equity_Growth","Change_5Y","Change_CPI","Foreign_Balances_Growth"),Lag=FALSE),
  NIE=list(Target="NIE",Transform="Difference",Terms=c("Loans_Change","Trading_Assets_Change",
    "CRE_Change","Foreign_Balances_Change"),Lag=TRUE),
  IE_legacy=list(Target="IE",Transform="Level",Terms=c("Repos","Subordinated_Debt",
    "Trading_Liabilities","BBB_Yield","Rate_Borrowing"),Lag=TRUE)
)
final_rows <- tail(seq_along(quarters),window)
observed <- make_inputs(macro,balance)
fit_one <- function(spec) {
  level <- outcomes[[spec$Target]]
  response <- if (spec$Transform=="Difference") diff1(level) else level
  regressors <- observed[spec$Terms]
  if (spec$Lag) regressors$Outcome_Lag <- lag1(response)
  data <- cbind(data.frame(Response=response),regressors)
  fit <- stats::lm(stats::reformulate(names(regressors),response="Response"),
                   data=data[final_rows,,drop=FALSE],na.action=stats::na.fail)
  stopifnot(all(is.finite(coef(fit))))
  list(Fit=fit,Start=tail(level,1L),Prior_Response=tail(response,1L))
}
fits <- lapply(models,fit_one)

run_components <- function(features) {
  pred <- lapply(names(models),function(id) {
    spec <- models[[id]]
    fitted <- fits[[id]]
    position <- fitted$Start
    previous_response <- fitted$Prior_Response
    f <- numeric(nrow(features))
    for (i in seq_len(nrow(features))) {
      x <- features[i,spec$Terms,drop=FALSE]
      if (spec$Lag) x$Outcome_Lag <- previous_response
      prediction <- as.numeric(stats::predict(fitted$Fit,newdata=x))
      position <- if (spec$Transform=="Difference") position+prediction else prediction
      f[i] <- position
      previous_response <- prediction
    }
    stopifnot(all(is.finite(f)))
    f
  })
  names(pred) <- names(models)
  as.data.frame(pred)
}

run_scenario <- function(label) {
  prescribed <- scenario_inputs[[label]]
  # Hold the last training macro observations flat for the two bridge
  # quarters. Use the unmodified official macro data from 2025 Q1 onward.
  bridge_macro <- macro[rep(nrow(macro),length(bridge_dates)),c("Date",macro_cols)]
  bridge_macro$Date <- bridge_dates
  future_macro <- rbind(bridge_macro,prescribed[c("Date",macro_cols)])
  stopifnot(identical(future_macro$Date,future_dates),
            all(future_macro[3:11,macro_cols]==prescribed[macro_cols]))
  # Static balance sheet: keep all balances at the 2024 Q2 close.
  future_balance <- balance[rep(nrow(balance),length(future_dates)),,drop=FALSE]
  future_balance$Date <- future_dates
  mac_history <- tail(macro[c("Date",macro_cols)],2L)
  bal_history <- tail(balance,2L)
  all_features <- make_inputs(rbind(mac_history,future_macro),rbind(bal_history,future_balance))
  next_features <- tail(all_features,length(future_dates))
  projected <- run_components(next_features)
  result <- data.frame(Scenario=label,Quarter=future_dates,
                       Phase=c(rep("Bridge",length(bridge_dates)),rep("Scenario",length(scenario_dates))),
                       projected)
  stopifnot(all(as.matrix(result[c("II","IE","NIR","NIE")])>0))
  result$PPNR <- ppnr(result)
  result$PPNR_with_legacy_IE <- result$II-result$IE_legacy+result$NIR-result$NIE
  scenario_rows <- result$Phase=="Scenario"
  result$Cumulative_PPNR <- NA_real_
  result$Cumulative_PPNR_with_legacy_IE <- NA_real_
  result$Cumulative_PPNR[scenario_rows] <- cumsum(result$PPNR[scenario_rows])
  result$Cumulative_PPNR_with_legacy_IE[scenario_rows] <- cumsum(result$PPNR_with_legacy_IE[scenario_rows])

  used <- data.frame(Scenario=label,Quarter=future_dates,Phase=result$Phase,
                     future_macro[macro_cols],check.names=FALSE)
  # Compare the inputs actually used by the two interest equations.
  stopifnot(all(next_features$Rate_3M[-1L]==head(future_macro[["3-month Treasury rate"]],-1L)))
  feature_record <- cbind(result[c("Scenario","Quarter","Phase")],next_features)
  list(Results=result,Macro=used,Features=feature_record)
}
runs <- lapply(names(scenario_inputs),run_scenario)
collect <- function(k) do.call(rbind,lapply(runs,function(x) x[[k]]))
all_results <- collect("Results")
scenario_results <- all_results[all_results$Phase=="Scenario",]
stopifnot(nrow(scenario_results)==18L)
write <- function(x,name) write.csv(x,file.path(output_dir,name),row.names=FALSE)
write(collect("Macro"),"macro_paths_used.csv")
write(collect("Features"),"model_inputs_used.csv")
write(all_results,"bridge_and_scenario_forecasts.csv")
write(scenario_results,"quarterly_scenario_ppnr.csv")
summaries <- do.call(rbind,lapply(split(scenario_results,scenario_results$Scenario),function(d) {
  data.frame(Scenario=d$Scenario[1L],Quarters=nrow(d),Cumulative_PPNR=sum(d$PPNR),
             Cumulative_PPNR_with_legacy_IE=sum(d$PPNR_with_legacy_IE),
             Lowest_Quarter=d$Quarter[which.min(d$PPNR)],Lowest_Quarterly_PPNR=min(d$PPNR),
             Total_II=sum(d$II),Total_IE=sum(d$IE),Total_NIR=sum(d$NIR),Total_NIE=sum(d$NIE),
             Legacy_IE_Nonpositive_Quarters=sum(d$IE_legacy<=0))
}))
stopifnot(max(abs(summaries$Cumulative_PPNR-
                    (summaries$Total_II-summaries$Total_IE+summaries$Total_NIR-summaries$Total_NIE)))<1e-10)
write(summaries,"scenario_summary.csv")
fit_specs <- do.call(rbind,lapply(names(models),function(id) {
  model <- models[[id]]
  f <- fits[[id]]$Fit
  coefficients <- summary(f)$coefficients
  data.frame(Model=id,Response=model$Transform,Fit_Start=quarters[min(final_rows)],
             Fit_End=quarters[max(final_rows)],N=nobs(f),
             R2=summary(f)$r.squared,Term=rownames(coefficients),
             Estimate=coefficients[,1L],P_Value=coefficients[,4L],row.names=NULL)
}))
write(fit_specs,"scenario_model_coefficients.csv")
print(summaries,row.names=FALSE)
print(scenario_results[c("Scenario","Quarter","II","IE","NIR","NIE","PPNR","Cumulative_PPNR")],row.names=FALSE)


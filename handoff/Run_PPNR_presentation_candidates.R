# Training-only Morgan Stanley PPNR model comparison and Fed scenario.
# Run from the project root: Rscript --vanilla Run_PPNR_presentation_candidates.R
source("OLS_origin_predictors.R")
outdir <- file.path("results","ppnr_presentation_candidates")
fed_dir <- file.path("results","ppnr_fed_2025_severely_adverse")
window <- 32L
horizon <- 9L
cap <- 2000000L
fits <- 0L
fit <- function(x, y) {
  if (fits >= cap) stop("Fit limit reached.")
  fits <<- fits+1L
  model <- stats::lm.fit(x,y)
  if (model$rank < ncol(x) || any(!is.finite(model$coefficients))) return(NULL)
  model$coefficients
}
read <- function(f,...) read.csv(f,check.names=FALSE,...)
train <- read("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv")
date <- as.Date(train$Date)
year <- as.integer(format(date,"%Y"))
quarter <- 1L+(as.integer(format(date,"%m"))-1L)%/%3L
quarters <- paste0(year," Q",quarter)
targets <- c("II","IE","NIR","NIE")
y <- train[c("Total interest income","Total interest expense",
             "Total noninterest income","Total noninterest expense")]/1e6
names(y) <- targets
aggregate_ppnr <- function(x) x$II-x$IE+x$NIR-x$NIE
ppnr <- aggregate_ppnr(y)
n <- nrow(y)
stopifnot(n==62L, quarters[1L]=="2009 Q1", quarters[n]=="2024 Q2",
          all(diff(4L*year+quarter)==1L),max(abs(ppnr-train$PPNR/1e6))<1e-10)
inputs <- read_ppnr_origin_sources(quarters)
macro <- inputs$Macroeconomic
balance <- inputs$Balance
macro_columns <- setdiff(names(macro),c("Scenario Name","Date"))

# Use only the training-date portion of the public FR Y-9C source snapshot.
archive <- read("y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv",nrows=n)
stopifnot(identical(as.character(archive$ReportDate),as.character(train$Date)),
          all(archive$RSSD_ID==2162966))
quarterly <- function(code) {
  level <- archive[[code]]/1e6
  use <- which(quarter!=1L)
  level[use] <- level[use]-level[use-1L]
  level
}
funding_expense <- data.frame(Repo=quarterly("BHCK4180"),Borrowing=quarterly("BHCK4185"),
                              SubDebt=quarterly("BHCK4397"),SignedOther=quarterly("BHCK4398"))
funding_expense$Deposits <- y$IE-rowSums(funding_expense)
reported_deposits <- Reduce("+",lapply(c("BHCKHK03","BHCKHK04","BHCK6761","BHCK4172"),quarterly))
checks <- is.finite(reported_deposits)
stopifnot(sum(checks)==30L,
          max(abs(funding_expense$Deposits[checks]-reported_deposits[checks]))<1e-10,
          all(funding_expense$Deposits>=0),max(abs(rowSums(funding_expense)-y$IE))<1e-10)
# Quarter-end amounts as proxies for the underlying exposure. The "other"
# line is signed and uses the sum of trading liabilities and other borrowing.
bucket_balances <- function(bs) {
  pick <- function(v) bs[[v]]/1e6
  data.frame(Repo=pick("Repos"),Borrowing=pick("Other borrowed money"),
    SubDebt=pick("Subordinated debt"),SignedOther=pick("Trading liabilities")+pick("Other borrowed money"),
    Deposits=pick("Interest-bearing domestic deposits")+pick("Interest-bearing foreign deposits"))
}
dollars <- bucket_balances(balance)
stopifnot(all(as.matrix(dollars)>0))
bucket_rates <- 400 * funding_expense/dollars
lag1 <- function(x) c(NA_real_,head(x,-1L))
change <- function(x) c(NA_real_,diff(x))
growth <- function(x) ppnr_transform_predictor(x,"LogGrowth")
macro_features <- function(m,bs) {
  get <- function(k) bs[[k]]/1e6
  rate <- m[["3-month Treasury rate"]]
  spreads <- m[["10-year Treasury yield"]]-rate
  data.frame(Short=rate,BBB=m[["BBB corporate yield"]],TermSpread=spreads,
    Rate_3M_Lag=lag1(rate),Loans_Lag=lag1(get("Loans held for investment")),
    Reverse_Repos_Lag=lag1(get("Reverse repos")),
    Balances_Growth_Lag=lag1(growth(get("Interest-bearing balances US"))),
    Funding_Exposure=rate*(get("Repos")+get("Other borrowed money")+
        get("Interest-bearing domestic deposits")+get("Interest-bearing foreign deposits"))/100,
    Real_Disposable_Growth=m[["Real disposable income growth"]],
    Reverse_Repos_Change=change(get("Reverse repos")),
    Equity_Growth=growth(m[["Dow Jones Total Stock Market Index (Level)"]]),
    Change_5Y=change(m[["5-year Treasury yield"]]),Change_CPI=change(m[["CPI inflation rate"]]),
    Foreign_Balances_Growth=growth(get("Interest-bearing balances foreign")),
    Loans_Change=change(get("Loans held for investment")),
    Trading_Assets_Change=change(get("Trading assets")),
    CRE_Change=change(m[["Commercial Real Estate Price Index (Level)"]]),
    Foreign_Balances_Change=change(get("Interest-bearing balances foreign")))
}
observed <- macro_features(macro,balance)
components <- list(
  II=list(Target="II",Form="Level",Lag=TRUE,Terms=c("Rate_3M_Lag","Loans_Lag","Reverse_Repos_Lag","Balances_Growth_Lag")),
  IE_simple=list(Target="IE",Form="Level",Lag=FALSE,Terms="Funding_Exposure"),
  NIR_selected=list(Target="NIR",Form="Difference",Lag=FALSE,Terms=c("Real_Disposable_Growth",
    "Reverse_Repos_Change","Equity_Growth","Change_5Y","Change_CPI","Foreign_Balances_Growth")),
  NIE_selected=list(Target="NIE",Form="Difference",Lag=TRUE,Terms=c("Loans_Change","Trading_Assets_Change",
    "CRE_Change","Foreign_Balances_Change")),
  NIR_compact=list(Target="NIR",Form="Difference",Lag=TRUE,Terms="Equity_Growth"),
  NIE_compact=list(Target="NIE",Form="Difference",Lag=TRUE,Terms="CRE_Change"),
  NII_AR=list(Target="NII",Form="Asset ratio",Lag=TRUE,Terms=character(0)),
  NII_macro=list(Target="NII",Form="Asset ratio",Lag=TRUE,Terms=c("Short","TermSpread"))
)
target_values <- c(as.list(y),list(NII=y$II-y$IE))
historical_assets <- balance[["Total assets"]]/1e6

estimate_component <- function(s,o) {
  z <- target_values[[s$Target]][seq_len(o)]
  response <- switch(s$Form, Level=z,Difference=change(z),
                     "Asset ratio"=400*z/historical_assets[seq_len(o)])
  x <- observed[seq_len(o),s$Terms,drop=FALSE]
  if (s$Lag) x$Lag <- lag1(response)
  rows <- seq.int(o-window+1L,o)
  b <- fit(cbind(Intercept=1,as.matrix(x[rows,,drop=FALSE])),response[rows])
  if (is.null(b) || (s$Lag && abs(b[["Lag"]])>=1)) return(NULL)
  list(Beta=b,Response=response[o],Level=z[o])
}
project_component <- function(s,b,x,balance_path) {
  if (is.null(b)) return(rep(NA_real_,nrow(x)))
  last_response <- b$Response
  last_level <- b$Level
  answer <- numeric(nrow(x))
  for (h in seq_len(nrow(x))) {
    terms <- c(Intercept=1,unlist(x[h,s$Terms,drop=FALSE],use.names=TRUE))
    if (s$Lag) terms["Lag"] <- last_response
    last_response <- sum(terms[names(b$Beta)]*b$Beta)
    last_level <- switch(s$Form,Level=last_response,Difference=last_level+last_response,
                         "Asset ratio"=last_response*balance_path[["Total assets"]][h]/4e8)
    answer[h] <- last_level
  }
  answer
}

# Regress annualized funding costs per dollar of balance on a reference yield.
# Anchor fitted spreads to the median residual of the last eight quarters.
# Repricing speeds are fixed scenario assumptions, not tuned to the Fed total.
speeds <- list(Faster=c(Repo=1,Deposits=.65,Borrowing=.45,SubDebt=0,SignedOther=.45),
               Slower=c(Repo=1,Deposits=.40,Borrowing=.25,SubDebt=0,SignedOther=.25))
estimate_funding <- function(o, borrowing_reference) {
  i <- seq.int(o-window+1L,o)
  result <- list()
  for (k in names(bucket_rates)) {
    y0 <- bucket_rates[[k]][i]
    if (k=="SubDebt") {
      result[[k]] <- c(Anchor=median(tail(y0,8L)),Slope=0)
      next
    }
    x <- if (k=="Borrowing") observed[[borrowing_reference]][i] else observed$Short[i]
    beta <- fit(cbind(1,x),y0)
    stopifnot(!is.null(beta))
    slope <- unname(beta[2L])
    if (k!="SignedOther") slope <- max(0,slope)
    result[[k]] <- c(Anchor=median(tail(y0-slope*x,8L)),Slope=slope)
  }
  result
}
project_funding <- function(model,o,x,balance_path,speed,borrowing_reference) {
  future_balances <- bucket_balances(balance_path)
  result <- setNames(lapply(names(bucket_rates),function(k) {
    current <- bucket_rates[[k]][o]
    z <- numeric(nrow(x))
    for (h in seq_len(nrow(x))) {
      reference <- if (k=="Borrowing") x[[borrowing_reference]][h] else x$Short[h]
      target <- model[[k]][["Anchor"]]+model[[k]][["Slope"]]*reference
      if (k!="SignedOther") target <- max(0,target)
      if (k=="Repo") target <- max(x$Short[h],target)
      # Hold the recent median debt yield in the scenario from horizon 1.
      current <- if (k=="SubDebt") target else current+speed[[k]]*(target-current)
      z[h] <- current*future_balances[[k]][h]/400
    }
    z
  }),names(bucket_rates))
  as.data.frame(result)
}

# Each forecast family uses the same source path. Direct NII variants recover
# gross II by adding the modeled IE, keeping all four PPNR lines coherent.
families <- data.frame(
  Model=c("Previous selected","Split funding, BBB borrowing","Split funding, short-rate borrowing",
          "Compact split funding","Repeat NII + compact","Direct NII AR","Direct NII macro"),
  Income=c("II","II","II","II","NII_last","NII_AR","NII_macro"),
  Expense=c("IE_simple","BBB - slower","Short - slower","Short - slower","Short - slower","Short - slower","Short - slower"),
  NIR=c("NIR_selected","NIR_selected","NIR_selected","NIR_compact","NIR_compact","NIR_compact","NIR_compact"),
  NIE=c("NIE_selected","NIE_selected","NIE_selected","NIE_compact","NIE_compact","NIE_compact","NIE_compact"))
estimate_bank_funding <- function(o) {
  setNames(lapply(c("Short","BBB"),function(ref) estimate_funding(o,ref)),c("Short","BBB"))
}
create_paths <- function(o,future_macro,bank_models,funding_model) {
  m <- rbind(macro[c(o-1L,o),macro_columns],future_macro[macro_columns])
  bal <- balance[c(o-1L,o,rep(o,nrow(future_macro))),,drop=FALSE]
  x <- tail(macro_features(m,bal),nrow(future_macro))
  future_bal <- tail(bal,nrow(future_macro))
  base <- setNames(lapply(names(components),function(id) {
    project_component(components[[id]],bank_models[[id]],x,future_bal)
  }),names(components))
  base$NII_last <- rep(target_values$NII[o],nrow(x))
  bucket_options <- expand.grid(Reference=c("Short","BBB"), Speed=names(speeds),stringsAsFactors=FALSE)
  buckets <- setNames(lapply(seq_len(nrow(bucket_options)), function(i) {
    option <- bucket_options[i,]
    project_funding(funding_model[[option$Reference]],o,x,future_bal,
                    speeds[[option$Speed]],option$Reference)
  }), paste(bucket_options$Reference, tolower(bucket_options$Speed),sep=" - "))
  results <- setNames(lapply(seq_len(nrow(families)),function(i) {
    m <- families[i,]
    expense <- if (m$Expense=="IE_simple") base$IE_simple else rowSums(buckets[[m$Expense]])
    gross_income <- base[[m$Income]]+if(m$Income=="II") 0 else expense
    pred <- data.frame(II=gross_income,IE=expense,NIR=base[[m$NIR]],NIE=base[[m$NIE]])
    if (any(!is.finite(as.matrix(pred))) || any(as.matrix(pred)<=0)) pred[,] <- NA_real_
    pred
  }),families$Model)
  list(Forecasts=results,Buckets=buckets)
}

origins <- seq.int(match("2017 Q2",quarters),n-horizon)
early <- head(origins,5L)
later <- origins[origins>=max(early)+horizon]
stopifnot(length(origins)==20L,length(later)==7L,
          max(early)+horizon < min(later)+1L)
make_origin_macro <- function(o) {
  current <- macro[o,macro_columns,drop=FALSE]
  f <- current[rep(1L,horizon),,drop=FALSE]
  term <- "3-month Treasury rate"
  history <- macro[[term]][seq.int(o-window+1L,o)]
  b <- fit(cbind(1,head(history,-1L)),tail(history,-1L))
  phi <- if(is.null(b)) 0 else max(0,min(.85,b[2L]))
  mean_recent <- mean(tail(history,8L))
  new_short <- mean_recent+phi^seq_len(horizon)*(current[[term]]-mean_recent)
  # Use the same parallel short-rate move for longer yields. Under Fed paths
  # every yield is supplied separately, and this proxy is never used.
  anchored <- f
  for (yield in c(term,"5-year Treasury yield","10-year Treasury yield","BBB corporate yield")) {
    anchored[[yield]] <- pmax(0,current[[yield]]+new_short-current[[term]])
  }
  list(Flat=f,Anchored=anchored)
}
add_ppnr <- function(x) cbind(x,NII=x$II-x$IE,PPNR=aggregate_ppnr(x))
rows_by_method <- list()
funding_rows <- list()
for (o in origins) {
  bank_models <- lapply(components,estimate_component,o=o)
  funding_model <- estimate_bank_funding(o)
  macros <- make_origin_macro(o)
  actual <- add_ppnr(y[o+seq_len(horizon),,drop=FALSE])
  for (method in c(names(macros),"Realized macro diagnostic")) {
    m <- if(method=="Realized macro diagnostic") macro[o+seq_len(horizon),macro_columns] else macros[[method]]
    derived <- create_paths(o,m,bank_models,funding_model)
    predictions <- derived$Forecasts
    funding_series <- lapply(derived$Buckets,rowSums)
    funding_series[["One-factor expense"]] <- predictions[["Previous selected"]]$IE
    funding_series[["Last observed expense"]] <- rep(y$IE[o],horizon)
    funding_rows[[length(funding_rows)+1L]] <- do.call(rbind,lapply(names(funding_series),function(k) {
      data.frame(Origin=quarters[o],Macro_Method=method,Expense_Model=k,
                 Horizon=seq_len(horizon),Target_Quarter=quarters[o+seq_len(horizon)],
                 Actual_IE=actual$IE,Forecast_IE=funding_series[[k]])
    }))
    predictions[["Last observed PPNR"]] <- y[rep(o,horizon),,drop=FALSE]
    for (name in names(predictions)) {
      a <- actual
      b <- add_ppnr(predictions[[name]])
      names(a) <- paste0("Actual_",names(a))
      names(b) <- paste0("Forecast_",names(b))
      rows_by_method[[length(rows_by_method)+1L]] <- data.frame(
        Model=name,Macro_Method=method,Origin=quarters[o],Horizon=seq_len(horizon),
        Target_Quarter=quarters[o+seq_len(horizon)],a,b,row.names=NULL)
    }
  }
}
rolling <- do.call(rbind,rows_by_method)
scopes <- list(All=quarters[origins],Early=quarters[early],Later=quarters[later])
funding_backtest <- do.call(rbind,funding_rows)
funding_scores <- do.call(rbind,lapply(names(scopes),function(scope) {
  rows <- funding_backtest[funding_backtest$Origin %in% scopes[[scope]],]
  blocks <- split(rows,list(rows$Macro_Method,rows$Expense_Model),drop=TRUE)
  do.call(rbind,lapply(blocks,function(z) {
    error <- abs(z$Forecast_IE-z$Actual_IE)
    data.frame(Scope=scope,Macro_Method=z$Macro_Method[1L],Expense_Model=z$Expense_Model[1L],
               MAE_USD_bn=mean(error),H7_9_MAE_USD_bn=mean(error[z$Horizon>=7L]))
  }))
}))
# Two historical experiments: the rate cut and the subsequent tightening.
# These are conditional replays using realized training-period macro inputs.
transition_replays <- subset(funding_backtest,Macro_Method=="Realized macro diagnostic" &
                             Origin %in% c("2019 Q4","2022 Q1"))
transition_stats <- do.call(rbind,lapply(split(transition_replays,
  list(transition_replays$Origin,transition_replays$Expense_Model),drop=TRUE),function(z) {
  data.frame(Origin=z$Origin[1L],Expense_Model=z$Expense_Model[1L],
             H1_3_MAE=mean(abs(z$Actual_IE-z$Forecast_IE)[z$Horizon<=3L]),
             H9_Actual_IE=z$Actual_IE[z$Horizon==9L],
             H9_Forecast_IE=z$Forecast_IE[z$Horizon==9L],
             H1_9_MAE=mean(abs(z$Actual_IE-z$Forecast_IE)))
}))
score <- function(d,target) {
  f <- d[[paste0("Forecast_",target)]]
  actual <- d[[paste0("Actual_",target)]]
  error <- f-actual
  pp <- if(target=="NII") NA_real_ else mean(100*abs(error)/abs(actual))
  c(MAE=mean(abs(error)),MAPE=pp)
}
get_scores <- function(d) {
  do.call(rbind,lapply(c(targets,"NII","PPNR"),function(t) {
    data.frame(Target=t,MAE_USD_bn=unname(score(d,t)["MAE"]),
      MAPE_pct=unname(score(d,t)["MAPE"]),
      H7_9_MAE_USD_bn=unname(score(d[d$Horizon>=7L,],t)["MAE"]),
      H7_9_MAPE_pct=unname(score(d[d$Horizon>=7L,],t)["MAPE"]))
  }))
}
groups <- split(rolling,list(rolling$Model,rolling$Macro_Method),drop=TRUE)
all_scores <- do.call(rbind,lapply(groups,function(z) {
  do.call(rbind,lapply(names(scopes),function(scope) {
    d <- z[z$Origin %in% scopes[[scope]],]
    data.frame(Model=z$Model[1L],Macro_Method=z$Macro_Method[1L],Scope=scope,
               Origins=length(unique(d$Origin)),get_scores(d))
  }))
}))

# Freeze models on the first five complete paths. The two macro methods
# available at the origin compete here; realized macro is diagnostic only.
calibration <- subset(all_scores,Scope=="Early" & Macro_Method!="Realized macro diagnostic" &
                            Model!="Last observed PPNR" & Target=="PPNR" & is.finite(MAPE_pct))
validate_components <- function(name,method) {
  d <- subset(all_scores,Scope=="Early" & Model==name & Macro_Method==method)
  b <- subset(all_scores,Scope=="Early" & Model=="Last observed PPNR" & Macro_Method==method)
  p <- match(c("II","IE","NII"),d$Target)
  q <- match(c("II","IE","NII"),b$Target)
  all(is.finite(d$MAE_USD_bn[p])) && all(d$MAE_USD_bn[p]<=1.10*b$MAE_USD_bn[q])
}
calibration$Guard <- mapply(validate_components,calibration$Model,calibration$Macro_Method)
calibration <- calibration[order(!calibration$Guard,calibration$MAPE_pct,calibration$H7_9_MAPE_pct),]
early_benchmark <- subset(all_scores,Scope=="Early" & Target=="PPNR" &
                          Model=="Last observed PPNR" & Macro_Method=="Flat")
calibration$Beats_Benchmark <- calibration$MAPE_pct < early_benchmark$MAPE_pct &
  calibration$H7_9_MAPE_pct < early_benchmark$H7_9_MAPE_pct
eligible <- calibration[calibration$Guard & calibration$Beats_Benchmark,]
frozen <- if (nrow(eligible)) head(eligible,1L) else
  cbind(early_benchmark,Guard=TRUE,Beats_Benchmark=FALSE)
descriptive <- head(calibration[order(calibration$MAPE_pct),],1L)

# Keep the established two-quarter flat macro bridge. The published Fed
# scenario is read from its original CSV and never calibrated to Fed results.
scenario_quarters <- c(paste0("2025 Q",1:4),paste0("2026 Q",1:4),"2027 Q1")
bridge <- c("2024 Q3","2024 Q4")
final_components <- lapply(components,estimate_component,o=n)
final_funding <- estimate_bank_funding(n)
scenario_files <- c("Severely adverse"="fed_2025_severely_adverse_domestic.csv",
                    "Fed baseline"="fed_2025_baseline_domestic.csv")
scenario_run <- lapply(names(scenario_files),function(label) {
  input <- read(file.path(fed_dir,scenario_files[[label]]))
  input <- input[match(scenario_quarters,input$Date),]
  stopifnot(identical(input$Date,scenario_quarters), all(macro_columns %in% names(input)))
  fed <- rbind(macro[rep(n,2L),macro_columns],input[macro_columns])
  candidate <- create_paths(n,fed,final_components,final_funding)
  # Use the exact nine scenario rows. The two bridge quarters seed lags.
  ix <- length(bridge)+seq_along(scenario_quarters)
  table <- do.call(rbind,lapply(names(candidate$Forecasts),function(name) {
    y0 <- add_ppnr(candidate$Forecasts[[name]][ix,,drop=FALSE])
    data.frame(Model=name,Scenario=label,Quarter=scenario_quarters,y0,
               Cumulative_PPNR=cumsum(y0$PPNR),row.names=NULL)
  }))
  expense <- do.call(rbind,lapply(names(candidate$Buckets),function(speed) {
    b <- candidate$Buckets[[speed]][ix,,drop=FALSE]
    data.frame(Scenario=label,Quarter=scenario_quarters,Repricing=speed,b,Total_IE=rowSums(b))
  }))
  list(Forecasts=table,Expenses=expense)
})
scenario <- do.call(rbind,lapply(scenario_run,function(x) x$Forecasts))
bucket_forecasts <- do.call(rbind,lapply(scenario_run,function(x) x$Expenses))
scenario_summary <- do.call(rbind,lapply(split(scenario,list(scenario$Model,scenario$Scenario),drop=TRUE),function(z) {
  data.frame(Model=z$Model[1L],Scenario=z$Scenario[1L],Total_II=sum(z$II),Total_IE=sum(z$IE),
             Total_NII=sum(z$NII),Total_NIR=sum(z$NIR),Total_NIE=sum(z$NIE),
             PPNR_9Q=sum(z$PPNR),IE_Q2=z$IE[2L],IE_Q9=z$IE[9L])
}))

stopifnot(all(rolling$Target_Quarter<="2024 Q2"),
          max(abs(rowSums(bucket_forecasts[names(bucket_rates)])-bucket_forecasts$Total_IE))<1e-10,
          max(abs(aggregate_ppnr(scenario)-scenario$PPNR))<1e-10,
          all(is.finite(as.matrix(scenario[targets]))))
if (!isTRUE(get0("presentation_read_only", inherits = FALSE))) {
  dir.create(outdir,recursive=TRUE,showWarnings=FALSE)
  save <- function(x,path) write.csv(x,file.path(outdir,path),row.names=FALSE)
  save(data.frame(Quarter=quarters,funding_expense,Total_IE=y$IE),"training_funding_expense.csv")
  save(families,"model_families.csv")
  save(rolling,"training_forecasts.csv")
  save(all_scores,"training_scores.csv")
  save(calibration,"early_model_ranking.csv")
  save(frozen,"frozen_choice.csv")
  save(descriptive,"early_best_experimental.csv")
  save(scenario,"fed_scenario_forecasts.csv")
  save(scenario_summary,"fed_scenario_summary.csv")
  save(bucket_forecasts,"fed_expense_buckets.csv")
  save(funding_scores,"funding_training_scores.csv")
  save(transition_stats,"historical_rate_transition_replays.csv")
  # Hold the other three gross lines fixed while swapping only funding models.
  expense_sensitivity <- do.call(rbind,lapply(split(bucket_forecasts,
    list(bucket_forecasts$Scenario,bucket_forecasts$Repricing),drop=TRUE),function(z) {
      old <- scenario[scenario$Scenario==z$Scenario[1L] & scenario$Model=="Previous selected",]
      stopifnot(identical(as.character(old$Quarter),as.character(z$Quarter)))
      revised <- old$II-z$Total_IE+old$NIR-old$NIE
      data.frame(Scenario=z$Scenario[1L],Funding_Model=z$Repricing[1L],
                 IE_Q2=z$Total_IE[2L],IE_Q9=z$Total_IE[9L],Total_IE=sum(z$Total_IE),
                 PPNR_9Q=sum(revised))
  }))
  save(expense_sensitivity,"fed_funding_sensitivity.csv")
  funding_scenario_paths <- do.call(rbind,lapply(split(bucket_forecasts,
    list(bucket_forecasts$Scenario,bucket_forecasts$Repricing),drop=TRUE),function(z) {
      old <- scenario[scenario$Scenario==z$Scenario[1L] & scenario$Model=="Previous selected",]
      stopifnot(identical(as.character(old$Quarter),as.character(z$Quarter)))
      p <- old$II-z$Total_IE+old$NIR-old$NIE
      data.frame(Scenario=z$Scenario[1L],Funding_Model=z$Repricing[1L],Quarter=z$Quarter,
                 IE=z$Total_IE,PPNR=p,Cumulative_PPNR=cumsum(p))
    }))
  original_path <- data.frame(Scenario=scenario$Scenario[scenario$Model=="Previous selected"],
    Funding_Model="One-factor expense",scenario[scenario$Model=="Previous selected",
      c("Quarter","IE","PPNR","Cumulative_PPNR")])
  save(rbind(original_path,funding_scenario_paths),"fed_funding_sensitivity_paths.csv")
  save(data.frame(Fit_Count=fits,Cap=cap,Training_End=tail(quarters,1L),
                  Reported_Deposit_Reconciliations=sum(checks)),"run_summary.csv")
  print(subset(all_scores,Target=="PPNR" & Macro_Method=="Anchored"),row.names=FALSE)
  print(frozen,row.names=FALSE)
  print(scenario_summary,row.names=FALSE)
  cat("Estimation runs:",fits,"\n")

}

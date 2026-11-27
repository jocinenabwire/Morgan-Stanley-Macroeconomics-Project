# Training-only comparison focused on quarters 7-9.
# Run from the project root: Rscript --vanilla Run_PPNR_late_horizons.R
source("OLS_origin_predictors.R")

output_dir <- file.path("results", "ppnr_late_horizon_training")
window <- 32L
horizon <- 9L
late_horizons <- 7:9
fit_cap <- 2000000L
fit_counts <- c(rate = 0L, IE = 0L, II = 0L)
fit_regression <- function(type, design, response) {
  if (sum(fit_counts) >= fit_cap) stop("Estimation cap reached.")
  fit_counts[type] <<- fit_counts[type] + 1L
  stats::lm.fit(design, response)
}

train <- read.csv("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv", check.names = FALSE)
date <- as.Date(train$Date)
year <- as.integer(format(date, "%Y"))
quarter <- 1L + (as.integer(format(date, "%m"))-1L) %/% 3L
quarters <- paste(year, paste0("Q", quarter))
target_names <- c("II","IE","NIR","NIE")
components <- train[c("Total interest income","Total interest expense",
                      "Total noninterest income","Total noninterest expense")] / 1e6
names(components) <- target_names
sum_ppnr <- function(x) x[, "II"] - x[, "IE"] + x[, "NIR"] - x[, "NIE"]
stopifnot(nrow(train)==62L, quarters[1L]=="2009 Q1", tail(quarters,1L)=="2024 Q2",
          all(diff(4L*year+quarter)==1L), all(as.matrix(components)>0),
          max(abs(sum_ppnr(components)-train$PPNR/1e6))<1e-10)
origins <- seq.int(match("2017 Q2", quarters),nrow(train)-horizon)
early <- head(origins,5L)
later <- origins[origins >= max(early)+horizon]
stopifnot(length(origins)==20L, length(later)==7L)
origin_rows <- rep(origins,each=horizon)
steps <- rep(seq_len(horizon),length(origins))
target_rows <- origin_rows+steps
keys <- data.frame(Origin=quarters[origin_rows], Horizon=steps, Forecast_Quarter=quarters[target_rows])
scopes <- list(All=seq_along(steps), Early=which(origin_rows %in% early),
               Later=which(origin_rows %in% later))
stopifnot(max(target_rows[scopes$Early]) < min(target_rows[scopes$Later]))
actual <- components[target_rows, , drop=FALSE]
last <- components[origin_rows, , drop=FALSE]
actual_ppnr <- sum_ppnr(actual)
last_ppnr <- sum_ppnr(last)

source_data <- read_ppnr_origin_sources(quarters)
macro <- source_data$Macroeconomic
balance <- source_data$Balance
rate_3m <- macro[["3-month Treasury rate"]]
rate_5y <- macro[["5-year Treasury yield"]]
rate_bbb <- macro[["BBB corporate yield"]]
borrowed <- balance[["Other borrowed money"]]/1e6
funding <- (balance[["Repos"]]+balance[["Other borrowed money"]]+
              balance[["Interest-bearing domestic deposits"]]+balance[["Interest-bearing foreign deposits"]])/1e6
lending <- (balance[["Loans held for investment"]]+balance[["Reverse repos"]]+
              balance[["Interest-bearing balances US"]])/1e6
stopifnot(all(is.finite(c(rate_3m,rate_5y,rate_bbb,borrowed,funding,lending))))

# The candidate paths share the observed origin rate. The unrestricted AR(1)
# is kept as a diagnostic reference because its long-run behavior can explode.
rate_path_names <- c("Flat", "Anchored AR(1)", "Damped trend", "Curve anchor",
                     "Curve and trend", "Unbounded AR(1) reference")
rate_candidates <- head(rate_path_names, -1L)
forecast_rates <- function(o) {
  h <- seq_len(horizon)
  w <- tail(rate_3m[seq_len(o)], window)
  last_rate <- tail(w, 1L)
  rate_fit <- fit_regression("rate",cbind(1,head(w,-1L)),tail(w,-1L))$coefficients
  phi <- if (is.finite(rate_fit[2L])) rate_fit[2L] else 0
  ar_path <- vapply(h, function(k) {
    last_rate * phi^k + rate_fit[1L] * sum(phi^seq.int(0L,k-1L))
  },numeric(1))
  recent_mean <- mean(tail(w,8L))
  anchored <- recent_mean + max(0,min(.85,phi))^h * (last_rate-recent_mean)
  trend <- pmax(0,last_rate+(last_rate-w[length(w)-4L])/4 * cumsum(.7^(h-1L)))
  # Use the observed five-year yield as a signal, adjusted for the typical
  # five-year/three-month spread in that origin's 32-quarter window.
  rows <- seq.int(o-window+1L,o)
  normalized_curve <- max(0,rate_5y[o]-median(rate_5y[rows]-rate_3m[rows]))
  curve <- normalized_curve + .8^h * (last_rate-normalized_curve)
  setNames(list(rep(last_rate,horizon),anchored,trend,curve,(curve+trend)/2,ar_path),
           rate_path_names)
}
make_inputs <- function(rate,bbb,borrowing,fund,lend) {
  data.frame(Rate=rate, BBB=bbb,
             Borrowing_Exposure=rate*borrowing/100,
             Funding_Exposure=rate*fund/100,
             Lending_Exposure=rate*lend/100)
}
observed_inputs <- make_inputs(rate_3m,rate_bbb,borrowed,funding,lending)

# Delta anchored fits use changes through the origin, then anchor every
# forecast to the actual component at the origin. The funding rate channel
# in those models must have a nonnegative estimated slope.
spec <- function(id,target,form,terms) list(ID=id,Target=target,Form=form,Terms=terms)
models <- list(
  spec("IE_funding_level","IE","Level","Funding_Exposure"),
  spec("IE_lag_funding","IE","Level",c("Lag","Funding_Exposure")),
  spec("IE_lag_borrowing","IE","Level",c("Lag","Borrowing_Exposure")),
  spec("IE_lag_BBB_funding","IE","Level",c("Lag","BBB","Funding_Exposure")),
  spec("IE_anchor_funding","IE","Anchor","Funding_Exposure"),
  spec("IE_anchor_borrowing","IE","Anchor","Borrowing_Exposure"),
  spec("IE_anchor_rate","IE","Anchor","Rate"),
  spec("IE_log_anchor_rate","IE","LogAnchor","Rate"),
  spec("II_lending_level","II","Level","Lending_Exposure"),
  spec("II_lag_lending","II","Level",c("Lag","Lending_Exposure")),
  spec("II_anchor_lending","II","Anchor","Lending_Exposure"),
  spec("II_anchor_rate","II","Anchor","Rate"),
  spec("II_log_anchor_rate","II","LogAnchor","Rate")
)
names(models) <- vapply(models,function(x) x$ID,character(1))
expense_ids <- names(Filter(function(x) x$Target=="IE",models))
income_ids <- names(Filter(function(x) x$Target=="II",models))
is_anchored <- function(s) s$Form %in% c("Anchor","LogAnchor")
estimate_component <- function(s,o) {
  y <- components[[s$Target]]
  rows <- seq.int(o-window+1L,o)
  terms <- setdiff(s$Terms,"Lag")
  x <- as.matrix(observed_inputs[rows,terms,drop=FALSE])
  if (is_anchored(s)) {
    denominator <- as.matrix(observed_inputs[rows-1L,terms,drop=FALSE])
    response <- if (s$Form=="LogAnchor") log(y[rows])-log(y[rows-1L]) else y[rows]-y[rows-1L]
    design <- x-denominator
  } else {
    design <- cbind(Intercept=1,x)
    if ("Lag" %in% s$Terms) design <- cbind(design,Lag=y[rows-1L])
    response <- y[rows]
  }
  fit <- fit_regression(s$Target,design,response)
  b <- fit$coefficients
  unstable_lag <- "Lag" %in% names(b) && is.finite(b[["Lag"]]) && abs(b[["Lag"]])>=1
  if (fit$rank < ncol(design) || any(!is.finite(b)) || unstable_lag ||
      (is_anchored(s) && any(b<0))) return(NULL)
  b
}
forecast_component <- function(s,b,o,projected) {
  if (is.null(b)) return(rep(NA_real_, horizon))
  last_level <- components[[s$Target]][o]
  terms <- setdiff(s$Terms,"Lag")
  x <- as.matrix(projected[terms])
  if (is_anchored(s)) {
    anchor <- as.numeric(observed_inputs[o,terms,drop=FALSE])
    effect <- drop(sweep(x,2,anchor,"-") %*% b)
    values <- if (s$Form=="LogAnchor") last_level*exp(effect) else last_level+effect
  } else {
    previous <- last_level
    values <- numeric(horizon)
    for (h in seq_len(horizon)) {
      row <- c(Intercept=1,x[h,],if ("Lag" %in% names(b)) c(Lag=previous))
      previous <- sum(row[names(b)]*b)
      values[h] <- previous
    }
  }
  if (any(!is.finite(values)) || any(values<=0)) return(rep(NA_real_,horizon))
  values
}

bank_paths <- setNames(lapply(rate_candidates,function(x) {
  matrix(NA_real_,nrow(keys),length(models),dimnames=list(NULL,names(models)))
}),rate_candidates)
rate_forecasts <- list()
for (o in origins) {
  rates <- forecast_rates(o)
  fits <- lapply(models,estimate_component,o=o)
  ii <- which(origin_rows==o)
  for (method in rate_path_names) {
    path <- rates[[method]]
    rate_forecasts[[length(rate_forecasts)+1L]] <- data.frame(Method=method,keys[ii,],
      Actual=rate_3m[target_rows[ii]],Forecast=path)
    if (!method %in% rate_candidates) next
    # Flat volumes isolate differences caused by rates. BBB maintains its
    # observed spread over the 3-month path in this experiment.
    projected <- make_inputs(path,pmax(0,path+rate_bbb[o]-rate_3m[o]),
                             borrowed[o],funding[o],lending[o])
    for (id in names(models)) {
      bank_paths[[method]][ii,id] <- forecast_component(models[[id]],fits[[id]],o,projected)
    }
  }
}
stopifnot(sum(fit_counts)==length(origins)*(length(models)+1L))
rate_forecasts <- do.call(rbind,rate_forecasts)

mae <- function(a,f) if(any(!is.finite(f))) NA_real_ else mean(abs(a-f))
mape <- function(a,f) if(any(!is.finite(f))) NA_real_ else mean(100*abs(a-f)/abs(a))
component_path <- function(method,id,target) {
  if (id=="Last") return(last[[target]])
  bank_paths[[method]][,id]
}
bank_pair <- function(method,ii,ie) {
  p <- last
  p$II <- component_path(method,ii,"II")
  p$IE <- component_path(method,ie,"IE")
  p
}
score <- function(path,j) {
  late <- j[steps[j] %in% late_horizons]
  p <- sum_ppnr(path)
  c(PPNR_MAPE_7_9=mape(actual_ppnr[late],p[late]),
    PPNR_MAE_7_9=mae(actual_ppnr[late],p[late]),
    PPNR_MAPE_9=mape(actual_ppnr[j][steps[j]==9],p[j][steps[j]==9]),
    PPNR_MAPE_1_9=mape(actual_ppnr[j],p[j]),
    II_MAE_7_9=mae(actual$II[late],path$II[late]),
    IE_MAE_7_9=mae(actual$IE[late],path$IE[late]),
    Net_interest_MAE_7_9=mae(actual$II[late]-actual$IE[late],path$II[late]-path$IE[late]))
}
rank_pairs <- function(scope) {
  j <- scopes[[scope]]
  bench <- score(last,j)
  grid <- expand.grid(Method=rate_candidates, Interest_Income=c("Last",income_ids),
                      Interest_Expense=expense_ids, stringsAsFactors=FALSE)
  ranked <- lapply(seq_len(nrow(grid)),function(k) {
    x <- grid[k,]
    p <- bank_pair(x$Method,x$Interest_Income,x$Interest_Expense)
    result <- score(p,j)
    eligible <- all(is.finite(result))
    data.frame(Scope=scope,x,Type=if(x$Interest_Income=="Last") "Expense only" else "Paired interest",
               t(result), Eligible=eligible,
               Guard=eligible && result["IE_MAE_7_9"] <= bench["IE_MAE_7_9"] &&
                 result["II_MAE_7_9"] <= 1.10*bench["II_MAE_7_9"])
  })
  d <- do.call(rbind,ranked)
  d[order(!d$Guard,d$PPNR_MAPE_7_9,d$PPNR_MAE_7_9,d$IE_MAE_7_9,na.last=TRUE),]
}
rank_all <- rank_pairs("All")
rank_early <- rank_pairs("Early")
choose <- function(d,type) {
  candidates <- d[d$Type==type & d$Eligible, ,drop=FALSE]
  if(!nrow(candidates)) stop("No eligible candidate for ",type)
  candidates[1L,,drop=FALSE]
}
all_ie <- choose(rank_all,"Expense only")
all_pair <- choose(rank_all,"Paired interest")
early_ie <- choose(rank_early,"Expense only")
early_pair <- choose(rank_early,"Paired interest")
selectors <- rbind(all_ie,all_pair,early_ie,early_pair)
get_pair <- function(x) bank_pair(x$Method,x$Interest_Income,x$Interest_Expense)

forecast_list <- list(
  "Repeat last PPNR"=last,
  "Expense only, all-origin choice"=get_pair(all_ie),
  "Paired interest, all-origin choice"=get_pair(all_pair),
  "Expense only, fixed early"=get_pair(early_ie),
  "Paired interest, fixed early"=get_pair(early_pair)
)
# Sensitivity added after the main comparison: also guard the net interest
# margin against large offsetting changes in gross income and expense.
net_guard_results <- do.call(rbind,lapply(list(rank_all,rank_early),function(d) {
  scope <- d$Scope[1L]
  baseline_net <- score(last,scopes[[scope]])["Net_interest_MAE_7_9"]
  keep <- d$Guard & d$Net_interest_MAE_7_9 <= 1.10*baseline_net
  guarded <- d[which(keep), ,drop=FALSE]
  do.call(rbind,lapply(c("Expense only","Paired interest"),function(kind) {
    z <- guarded[guarded$Type==kind, ,drop=FALSE]
    if (!nrow(z)) return(NULL)
    chosen <- z[1L, ,drop=FALSE]
    do.call(rbind,lapply(c("All","Later"),function(evaluation) {
      data.frame(Selected_On=scope,Evaluated_On=evaluation,Type=kind,
                 Method=chosen$Method,Interest_Income=chosen$Interest_Income,
                 Interest_Expense=chosen$Interest_Expense,
                 t(score(get_pair(chosen),scopes[[evaluation]])))
    }))
  }))
}))
comparison_file <- file.path("results","ppnr_focused_training","comparison_forecasts.csv")
if (file.exists(comparison_file)) {
  prior <- read.csv(comparison_file)
  prior <- prior[prior$Model=="Frozen mix (early origins)",]
  stopifnot(identical(prior$Origin,keys$Origin), identical(prior$Horizon,keys$Horizon))
  forecast_list[["Previous focused mix, fixed early"]] <-
    setNames(prior[paste0("Forecast_",target_names)],target_names)
}
compare <- do.call(rbind,lapply(names(forecast_list),function(name) {
  do.call(rbind,lapply(names(scopes),function(scope) {
    data.frame(Model=name,Scope=scope,Origins=length(unique(origin_rows[scopes[[scope]]])),
               t(score(forecast_list[[name]],scopes[[scope]])))
  }))
}))
horizon_scores <- do.call(rbind,lapply(names(forecast_list),function(name) {
  do.call(rbind,lapply(names(scopes),function(scope) {
    p <- forecast_list[[name]]
    do.call(rbind,lapply(seq_len(horizon),function(h) {
      j <- scopes[[scope]][steps[scopes[[scope]]]==h]
      data.frame(Model=name,Scope=scope,Horizon=h,PPNR_MAPE=mape(actual_ppnr[j],sum_ppnr(p)[j]),
                 PPNR_MAE=mae(actual_ppnr[j],sum_ppnr(p)[j]),IE_MAE=mae(actual$IE[j],p$IE[j]))
    }))
  }))
}))
rate_scores <- do.call(rbind,lapply(names(scopes),function(scope) {
  do.call(rbind,lapply(rate_path_names,function(m) {
    f <- rate_forecasts[rate_forecasts$Method==m,]
    j <- scopes[[scope]]
    late <- j[steps[j] %in% late_horizons]
    finish <- j[steps[j]==9]
    data.frame(Scope=scope,Method=m,MAE_7_9_pp=mae(f$Actual[late],f$Forecast[late]),
               MAE_9_pp=mae(f$Actual[finish],f$Forecast[finish]))
  }))
}))
expense_scores <- rank_all[rank_all$Type=="Expense only",
                           c("Method","Interest_Expense","Eligible","IE_MAE_7_9","PPNR_MAPE_7_9")]
expense_scores <- expense_scores[order(expense_scores$IE_MAE_7_9),]

dir.create(output_dir,recursive=TRUE,showWarnings=FALSE)
write_result <- function(x,name) write.csv(x,file.path(output_dir,name),row.names=FALSE)
write_result(compare,"comparison_scores.csv")
write_result(net_guard_results,"net_interest_guard_sensitivity.csv")
write_result(horizon_scores,"scores_by_horizon.csv")
write_result(rate_scores,"rate_scores.csv")
write_result(rate_forecasts,"rate_forecasts.csv")
write_result(selectors,"selected_models.csv")
write_result(rbind(rank_all,rank_early),"all_pair_scores.csv")
write_result(expense_scores,"expense_model_scores.csv")
write_result(do.call(rbind,lapply(models,function(x) {
  data.frame(Model=x$ID,Target=x$Target,Form=x$Form,Terms=paste(x$Terms,collapse=" + "))
})),"model_formulas.csv")
write_result(data.frame(Type=names(fit_counts),Fits=unname(fit_counts)),"fit_counts.csv")
write_result(do.call(rbind,lapply(names(forecast_list),function(name) {
  p <- forecast_list[[name]]
  data.frame(Model=name,keys,Actual_PPNR=actual_ppnr,Predicted_PPNR=sum_ppnr(p),
             Actual_IE=actual$IE,Predicted_IE=p$IE,Actual_II=actual$II,Predicted_II=p$II)
})),"comparison_forecasts.csv")
print(compare[compare$Scope!="Early",],row.names=FALSE)
print(selectors[,c("Scope","Type","Method","Interest_Income","Interest_Expense","Guard")],row.names=FALSE)
cat("Fits:",sum(fit_counts),"of",fit_cap,"\n")


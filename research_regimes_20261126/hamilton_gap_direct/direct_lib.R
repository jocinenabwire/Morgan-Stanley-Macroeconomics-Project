# Direct, origin-known Hamilton gap (see PREREGISTRATION.md in this folder).
# Sources the previous test's library read-only (it in turn sources the frozen model). Writes nothing itself.
source("/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/research_regimes_20261126/hamilton_gap/hamilton_gap_lib.R")
dout <- file.path(proj_dir, "research_regimes_20261126/hamilton_gap_direct")

origins <- 34:53
min_pairs <- 20L
seed <- 20261126L
stopifnot(q[1L] == "2009 Q1", length(TA) == 62L, length(NIR) == 62L)

# Firm index j (may be <= 0 for pre-2009 lags) -> position in the gap series, which runs on all_labels.
p1 <- match("2009 Q1", all_labels)
gapAt <- function(G, j) G[p1 + j - 1L]

# Targets: ratios to quarter-end total assets, in percent (PREREGISTRATION 1.3).
line_bn <- list(R_NIR = NIR, R_A220 = A220, R_C888 = C888, R_C886 = C886)
ratio <- lapply(line_bn, function(x) 100 * x / TA)

# Secondary asset trend (PREREGISTRATION 4.2): half the median q/q TA growth over the 16 quarters ending at origin o.
ta_trend <- function(o) median(TA[(o - 15L):o] / TA[(o - 16L):(o - 1L)] - 1)

# Distributed-lag gap for origin/pair quarter s: mean of gaps at s-1..s-4 (PREREGISTRATION 2.3).
dl_gap <- function(G, s) Reduce(`+`, lapply(1:4, function(j) gapAt(G, s - j))) / 4

# Direct regression for origin o, lead h, target ratio series y (firm-indexed), gap series G from origin o's vintage.
# Pairs: targets t in max(o-31, 1+h)..o, origin s = t - h. Regression R_{s+h} = a + b*g_s + c*R_s (S0: no g).
# Forecast at origin o: a + b*g_o + c*R_o.
direct_fit <- function(o, h, y, G, spec) {
  tt <- seq.int(max(o - 31L, 1L + h), o)
  ss <- tt - h
  stopifnot(length(tt) >= min_pairs, max(tt) <= o, min(ss) >= 1L)   # V3: targets realized at origin
  yt <- y[tt]; ys <- y[ss]; yo <- y[o]
  if (spec == "S0") {
    X <- cbind(1, ys); xo <- c(1, yo); used <- integer(0)
  } else if (spec == "G1") {
    gs <- gapAt(G, ss - 1L); go <- gapAt(G, o - 1L)
    used <- c(ss - 1L, o - 1L)
    X <- cbind(1, gs, ys); xo <- c(1, go, yo)
  } else if (spec == "G4") {
    gs <- dl_gap(G, ss); go <- dl_gap(G, o)
    used <- c(outer(ss, 1:4, "-"), outer(o, 1:4, "-"))
    X <- cbind(1, gs, ys); xo <- c(1, go, yo)
  } else stop("unknown spec: ", spec)
  if (spec != "S0") {
    stopifnot(all(is.finite(X)), all(is.finite(xo)), max(used) <= o - 1L)   # V2: no gap at or after origin o
  }
  fit <- lm.fit(X, yt)
  b <- fit$coefficients
  stopifnot(all(is.finite(b)), fit$rank == ncol(X))
  list(yhat = sum(b * xo), n = length(tt), tmin = min(tt), tmax = max(tt), coef = b)
}

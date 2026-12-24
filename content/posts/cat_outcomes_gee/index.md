+++
draft = false
math = true
date = 2026-12-22T08:00:00-08:00
title = 'Categorical Outcomes, Part 5: GEE, Clustered Data and Population-Averaged Effects'
seoTitle = 'GEE in statsmodels: Sandwich SEs and Population-Averaged Effects'
description = "Why clustered data break GLM standard errors, and how generalized estimating equations fix them: sandwich and bias-reduced SEs, population-averaged vs subject-specific effects, and exposure."
abstract = 'Part 5 of a tutorial series on categorical outcomes in statsmodels moves to clustered data. It motivates GEE from what clustering does to naive standard errors (the design effect), derives the estimating equations and the sandwich covariance, shows by simulation how many clusters the sandwich needs and how much the bias-reduced covariance helps, explains why population-averaged logit coefficients are attenuated relative to subject-specific ones while log-link slopes are not, and covers working correlation choice, missing data, and exposure in a Poisson GEE.'
slug = ''
authors = ['Hunter Mills']
tags = ['python', 'statistics', 'statsmodels', 'gee', 'marginal-effects', 'categorical-data']
categories = ['Data Science']
externalLink = ''
series = ['Categorical Outcomes in statsmodels']
+++

Every model so far has assumed independent observations. Real data are often grouped: repeated visits by the same patient, students in the same school, claims from the same policyholder. Observations within a group share unmeasured traits, so they're more alike than observations from different groups.

## What clustering does to a GLM

Clustering usually leaves a GLM's point estimates reasonable. Its standard errors are a different matter. Take the simplest case, estimating a mean from $m$ clusters of size $n$ with within-cluster correlation $\rho$. The variance of the sample mean is inflated by the **design effect**

$$
\mathrm{DE} = 1 + (n - 1)\rho .
$$

With 4 visits per patient and $\rho = 0.3$, $\mathrm{DE} = 1.9$: the 1,000 visits carry about as much information as 525 independent ones. A model that treats them as 1,000 independent rows reports standard errors that are $\sqrt{1.9} \approx 1.4$ times too small. The problem is worst for covariates that are constant within a cluster, like a treatment assigned per patient. For those, the effective sample size is close to the number of clusters.

There are two broad fixes. A **mixed model** (GLMM) adds a random effect per cluster and models the dependence explicitly. **Generalized estimating equations** (GEE) keep the GLM's mean model from [Part 1]({{< ref "cat_outcomes_glm" >}}), use a rough *working* guess for the correlation, and then correct the standard errors so they don't depend on that guess being right. The two answer slightly different questions, as shown below.

## The estimating equations

For cluster $i$ with $n_i$ observations, keep the marginal mean model $g(\mu_{it}) = x_{it}^\top\beta$ and write the working covariance as

$$
V_i = \phi\,A_i^{1/2} R_i(\alpha)\,A_i^{1/2}, \qquad A_i = \operatorname{diag}\{V(\mu_{it})\},
$$

with $R_i(\alpha)$ a working correlation matrix (independence, exchangeable, AR(1), …). The GEE estimator solves

$$
\sum_{i=1}^{m} D_i^\top V_i^{-1}(y_i - \mu_i) = 0, \qquad D_i = \frac{\partial \mu_i}{\partial \beta^\top} .
$$

With $R_i = I$, this is exactly the GLM score equation from Part 1. As noted there, that equation only uses the mean and variance. **The key property** (Liang and Zeger, 1986): $\hat\beta$ is consistent if the *mean* model is correct, whether or not $R_i(\alpha)$ is. A better $R_i$ buys efficiency, not validity.

## The sandwich

Since $V_i$ may be wrong, the model-based variance $B^{-1}$ may be wrong too. The robust ("sandwich") variance replaces it with

$$
\widehat{\operatorname{Var}}(\hat\beta) = B^{-1} M B^{-1}, \qquad
B = \sum_i D_i^\top V_i^{-1} D_i, \qquad
M = \sum_i D_i^\top V_i^{-1}\,\hat e_i \hat e_i^\top\, V_i^{-1} D_i ,
$$

with $\hat e_i = y_i - \hat\mu_i$. The "meat" $M$ estimates the true variability of the estimating equation from the observed residuals, cluster by cluster, instead of trusting $V_i$. It's an empirical average over **clusters**, so its precision depends on the number of clusters $m$, not on $\sum_i n_i$.

In small samples the residuals $\hat e_i$ are too small, because each cluster helped fit $\hat\beta$. The **bias-reduced** covariance (Mancl and DeRouen, 2001; `cov_type="bias_reduced"`) inflates them by $(I - H_{ii})^{-1}$, where $H_{ii}$ is the cluster's leverage block.

### Pooled GLM with clustered SEs is independence GEE

An ordinary GLM fitted to all observations, ignoring the cluster labels when estimating its coefficients, is often called a *pooled GLM* in this setting. If its covariance is replaced with a cluster-robust sandwich, it becomes essentially the independence-working-correlation version of GEE: the estimating equation and point estimates are the same, and the cluster-robust standard errors agree asymptotically. Software can apply different small-sample scaling factors.

```python
pooled = smf.glm("y ~ x", df, family=sm.families.Binomial()).fit(
    cov_type="cluster", cov_kwds={"groups": df["id"]})
```

The GLM row in the example below uses model-based standard errors, so it illustrates what goes wrong without this correction. A pooled GLM with clustered SEs belongs alongside the independence-GEE row. Exchangeable GEE goes further: its working correlation changes the estimating equation and can improve efficiency, particularly for within-subject covariates, while the sandwich still protects against a misspecified working structure.

### How many clusters?

The sandwich is only reliable with enough clusters. To see how many is enough, I simulated a Poisson outcome with exposure, a log-normal subject effect, 4 visits per subject, and an `x` that is mostly subject-level. Under a log link, the population-averaged slope equals the subject-specific one (0.4), so coverage can be checked exactly. Each point is 400 replications:

![Coverage of 95% CIs by number of clusters: GLM, GEE robust, GEE bias-reduced](coverage.png)

| clusters | GLM model-based | GEE robust | GEE bias-reduced |
|---|---|---|---|
| 10 | 0.72 | 0.77 | 0.89 |
| 20 | 0.73 | 0.88 | 0.94 |
| 40 | 0.68 | 0.90 | 0.92 |
| 160 | 0.63 | 0.92 | 0.92 |
| 640 | 0.61 | 0.94 | 0.94 |

Three lessons:

- The model-based GLM interval gets *worse* with more data. Its center converges, but its width ignores the clustering.
- The bias-reduced covariance fixes most of the small-sample problem at 10–20 clusters.
- The usual "40–50 clusters is enough" undershoots here. With a skewed (log-normal) cluster effect and a mostly cluster-level covariate, the cluster contributions to $M$ are heavy-tailed, and the robust SE stays 10–15% too small until several hundred clusters. With a gentler random effect ($\sigma_u = 0.4$), the same design reaches nominal coverage by 160 clusters. In a diagnostic run at 160 clusters with $\sigma_u = 0.7$, the empirical SD was 0.062 against a mean robust SE of 0.054.

## Population-averaged vs subject-specific

The rest of this post uses a simulated cohort: 250 subjects, 4 visits each, a within-subject covariate `x`, a visit index `time`, a subject-level treatment `trt` (half the subjects), and a random intercept $u_i \sim N(0, 1.5^2)$:

$$
\operatorname{logit} P(y_{it} = 1 \mid x_{it}, u_i) = -1 + 0.8\,x_{it} + 0.35\,t + 0.6\,\mathrm{trt}_i + u_i .
$$

```python
# simulator: scripts/categorical_outcomes/_common.py, sim_clustered()
df = sim_clustered()      # 1,000 rows: id, time, x, trt, ybin, yord, ynom, count, expo
gee = smf.gee("ybin ~ x + time + trt", "id", df, family=sm.families.Binomial(),
              cov_struct=sm.cov_struct.Exchangeable()).fit()
```

The generating model is a mixed model, and its coefficients are **subject-specific**: 0.8 is the effect of `x` for a given subject, holding $u_i$ fixed. GEE doesn't estimate 0.8. It estimates the slope of the **population-averaged** curve,

$$
P(y = 1 \mid x) = \int \operatorname{expit}(x^\top\beta^{\mathrm{SS}} + u)\,\varphi(u;0,\sigma_u^2)\,du
\;\approx\; \operatorname{expit}\!\left(\frac{x^\top\beta^{\mathrm{SS}}}{\sqrt{1 + c^2\sigma_u^2}}\right),
\qquad c = \frac{16\sqrt3}{15\pi},
$$

which averages logistic curves and is flatter than any one of them (Zeger, Liang and Albert, 1988). With $\sigma_u = 1.5$ the attenuation factor is 0.75, so the PA slope for `x` is about 0.60. Projecting the exact PA curve onto a logit gives 0.574, and the mean over 200 simulated datasets is 0.573.

![Subject-specific curves, their population average, and the GEE fit](pa_vs_ss.png)

| | `x` | `time` | `trt` |
|---|---|---|---|
| subject-specific truth | 0.800 | 0.350 | 0.600 |
| population-averaged truth (exact projection) | 0.574 | 0.251 | 0.430 |
| GEE, exchangeable (robust SE) | 0.536 (0.070) | 0.216 (0.053) | 0.481 (0.178) |
| GEE, independence (robust SE) | 0.538 (0.077) | 0.216 (0.053) | 0.484 (0.178) |
| GLM logit (model-based SE) | 0.538 (0.073) | 0.216 (0.060) | 0.484 (**0.133**) |

The estimated working correlation is 0.27. Exchangeable and independence give nearly the same estimates. Exchangeable is a little more efficient for the within-subject `x` (SE 0.070 vs 0.077). The GLM's model-based SE for the subject-level `trt` is a quarter too small: the design effect at work.

Neither $\beta^{\mathrm{SS}}$ nor $\beta^{\mathrm{PA}}$ is "right". They answer different questions. PA: how does the *prevalence* change across the population if `x` shifts? SS: how do the *odds for a given subject* change? Policy and public-health questions are usually PA. Clinical prediction for one patient is usually SS (a GLMM). For identity and log links, the slopes coincide (the log link moves only the intercept, by $\sigma_u^2/2$). The gap is a feature of nonlinear links.

Marginal effects from a GEE are therefore population-averaged effects on the probability scale. That's arguably what marginal effects are for. The delta method from [Part 2]({{< ref "cat_outcomes_margins" >}}) applies unchanged, using the robust covariance:

```python
gee.get_margeff().summary_frame()
#        dy/dx  Std. Err.
# x     0.1218     0.0143
# time  0.0491     0.0118
# trt   0.1094     0.0395    (derivative; pass dummy=True for the 0 -> 1 change)
```

A unit increase in `x` raises the population prevalence by about 12 percentage points.

## Choosing a working correlation

- **Independence** is always valid for $\beta$, and it's the safe default when covariates vary over time. If the mean of $y_{it}$ depends on covariates from *other* visits (feedback, lagged effects), a non-diagonal $R$ gives **biased** estimates (Pepe and Anderson, 1994). Independence doesn't.
- **Exchangeable** suits clustered designs (subjects in sites) and short panels. **AR(1)** suits evenly spaced long panels.
- Compare structures on efficiency (smaller robust SEs) and stability, not on fit. QIC (`results.qic()`) is the GEE analogue of AIC.

## Missing data

Unweighted GEE is valid when dropout is **MCAR**, possibly depending on covariates. It isn't valid under **MAR**, where dropout depends on observed earlier responses. A likelihood-based model (GLMM) is valid under MAR; GEE needs inverse-probability weights for that (`weights=` with fitted retention probabilities).

## Exposure in a Poisson GEE

`exposure=` works as in Part 1, and the `get_margeff` caveat from Part 2 applies: it reports the rate scale.

```python
pois = smf.gee("count ~ x + time + trt", "id", df, family=sm.families.Poisson(),
               cov_struct=sm.cov_struct.Exchangeable(), exposure=df["expo"]).fit()
pois.get_margeff().margeff     # rate scale: exposure set to 1
```

The fitted log rate ratios are close to the truth ($\hat\beta_x = 0.419$ vs 0.4, $\hat\beta_{\text{time}} = 0.104$ vs 0.1). `get_margeff` returns 0.489 for `x`: the effect on the *rate*. The AME on the expected *count* at the observed follow-up is 0.793. Report the one your reader means, and say which it is.

## Modelling concerns

- **Count clusters, not rows.** Check the number of clusters and, if it's small, use `cov_type="bias_reduced"`.
- **PA coefficients are attenuated** relative to mixed-model ones. Don't compare across the two, and don't call an attenuated GEE logit coefficient "biased".
- **Cluster-level covariates** carry the information of $m$ clusters, not of $\sum n_i$ rows. Their robust SEs grow the most.
- **Within-cluster confounding.** If $u_i$ correlates with a time-varying covariate, neither GEE nor a random-intercept model removes it. That takes a within-cluster (fixed-effects or conditional) estimator.

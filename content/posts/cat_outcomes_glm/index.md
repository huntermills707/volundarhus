+++
draft = false
math = true
date = 2026-12-18T08:00:00-08:00
title = 'Categorical Outcomes, Part 1: GLMs, Links, Offsets and Exposures'
seoTitle = 'GLMs, Link Functions, Offsets and Exposures in statsmodels'
description = "Why binary and count outcomes need generalized linear models: exponential families, IRLS, logit vs probit vs cloglog, and what offsets and exposures really do."
abstract = 'The first post in a tutorial series on categorical outcomes in statsmodels. It motivates the generalized linear model from the failures of linear regression on a binary outcome, then sets up the exponential family, the score equations and IRLS, and the three binary links with the latent errors behind them. It closes with offsets and exposures: why ignoring an exposure that is correlated with a covariate biases the rate effect, how to test the offset coefficient, and why a binary outcome over a varying window calls for a cloglog link with a log-time offset.'
slug = ''
authors = ['Hunter Mills']
tags = ['python', 'statistics', 'statsmodels', 'glm', 'categorical-data']
categories = ['Data Science']
externalLink = ''
series = ['Categorical Outcomes in statsmodels']
+++

Fitting a logit, an ordered logit or a multinomial model in statsmodels takes a line or two. The hard part is everything around that line: which model the outcome actually calls for, what its coefficients mean, and how to turn them into something a stakeholder can act on. "The log-odds rise by 0.5" is a correct answer that nobody can use. "The probability rises by about 13 points, more for some people than others" is one they can.

This series is a tutorial on regression for categorical outcomes: what the models assume, how they're estimated, and how to use them in statsmodels. It starts where everything else is built: the generalized linear model.

All figures and numbers in the series are reproduced by the [scripts for this series](https://github.com/huntermills707/volundarhus/tree/main/scripts/categorical_outcomes).

## Why not linear regression?

Suppose the outcome is binary: a student is at least somewhat likely to apply to graduate school or isn't. Ordinary least squares on a 0/1 outcome, the *linear probability model*, fits $P(y = 1 \mid x) = x^\top\beta$ directly. It's easy to read, and it goes wrong in three ways:

1. **Predictions escape $[0, 1]$.** A straight line through a probability eventually predicts $-0.1$ or $1.2$.
2. **The variance isn't constant.** For a Bernoulli outcome, $\operatorname{Var}(y \mid x) = p(1 - p)$, which changes with $x$. OLS standard errors assume it doesn't.
3. **The effect is forced to be constant.** Moving a student from a 2% to a 4% chance is treated the same as moving one from 50% to 52%. Probabilities near the boundaries can't move as freely as probabilities in the middle.

Counts have the same problems: they can't be negative, their variance grows with their mean, and effects are naturally multiplicative. The fix in both cases is to keep a linear predictor but connect it to the mean through a curve, and to use a variance that matches the outcome. That's a generalized linear model.

## Three pieces

A GLM has a random component, a systematic component, and a link between them.

**Random component.** The response has an exponential-family density

$$
f(y;\theta,\phi) = \exp\left\{\frac{y\theta - b(\theta)}{a(\phi)} + c(y,\phi)\right\},
$$

with mean $\mu = b'(\theta)$ and variance $\operatorname{Var}(y) = a(\phi)\,b''(\theta) = \phi\,V(\mu)$. The variance function $V$ is what distinguishes the families: $V(\mu) = \mu(1-\mu)$ for the Bernoulli and $V(\mu) = \mu$ for the Poisson. That fixes problem 2.

**Systematic component.** A linear predictor $\eta_i = x_i^\top\beta + o_i$, where $o_i$ is a known offset (zero unless stated).

**Link.** A monotone $g$ with $g(\mu_i) = \eta_i$. Because $\eta$ ranges over the whole real line and $g^{-1}$ maps it into the valid range of $\mu$, predictions stay in bounds (problem 1). The effect of $x$ on $\mu$ is no longer constant (problem 3). The canonical link sets $\theta = \eta$: the logit for the Bernoulli, the log for the Poisson.

## Estimation only needs the mean and the variance

Differentiating the log-likelihood gives the score equations

$$
U(\beta) = \sum_{i=1}^n \frac{\partial \mu_i}{\partial \beta}\,\frac{y_i - \mu_i}{\phi\,V(\mu_i)} = 0 .
$$

Fisher scoring solves them as iteratively reweighted least squares (IRLS). With working weights and working response

$$
W_i = \frac{1}{V(\mu_i)\,g'(\mu_i)^2}, \qquad z_i = \eta_i - o_i + (y_i - \mu_i)\,g'(\mu_i),
$$

each step is a weighted regression, $\beta^{(t+1)} = (X^\top W X)^{-1} X^\top W z$. The inverse of $X^\top W X$ at convergence, times $\phi$, is the model-based covariance of $\hat\beta$.

Notice that $U(\beta)$ involves only $\mu_i$ and $V(\mu_i)$, not the full density. You can specify just a mean and a variance function and solve the same equation. That's quasi-likelihood, and it's why GLM machinery extends well beyond the textbook families.

## Three links for a binary mean

| link | $g(\mu)$ | $g^{-1}(\eta)$ | latent error |
|---|---|---|---|
| logit | $\log\frac{\mu}{1-\mu}$ | $\frac{1}{1+e^{-\eta}}$ | logistic, variance $\pi^2/3$ |
| probit | $\Phi^{-1}(\mu)$ | $\Phi(\eta)$ | standard normal |
| cloglog | $\log\{-\log(1-\mu)\}$ | $1-\exp(-e^{\eta})$ | extreme value (Gumbel) |

Each link corresponds to a latent-variable model. Imagine an unobserved propensity $y^\ast = x^\top\beta + \varepsilon$, and observe $y = 1$ when $y^\ast > 0$. The distribution of $\varepsilon$ in the last column determines the link. The logit and probit are symmetric about $\eta = 0$. The cloglog isn't: it approaches 1 much faster than it leaves 0.

![Inverse links for logit, probit and cloglog](inverse_links.png)

The logit is the default because its coefficients are log odds ratios: $e^{\beta_k}$ multiplies the odds of $y = 1$ per unit of $x_k$. The probit is natural when you think in terms of a normal latent variable. The cloglog has a hazard interpretation, covered with exposures below.

### Example: does the link matter?

The UCLA graduate-school data (400 students) records whether a student is *unlikely*, *somewhat likely* or *very likely* to apply. Collapse it to "at least somewhat likely" and model it on whether a parent has a graduate degree (`pared`), whether the undergraduate institution is public (`public`), and GPA.

```python
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

df = pd.read_stata("https://stats.oarc.ucla.edu/stat/data/ologit.dta")
df["applied"] = (df["apply"] != "unlikely").astype(int)

links = {"logit": sm.families.links.Logit(),
         "probit": sm.families.links.Probit(),
         "cloglog": sm.families.links.CLogLog()}
fits = {name: smf.glm("applied ~ pared + public + gpa", df,
                      family=sm.families.Binomial(link)).fit()
        for name, link in links.items()}
```

| | logit | probit | cloglog |
|---|---|---|---|
| Intercept | −1.983 | −1.227 | −1.749 |
| pared | 1.060 | 0.656 | 0.723 |
| public | −0.201 | −0.127 | −0.167 |
| gpa | 0.548 | 0.339 | 0.376 |
| AIC | 537.92 | 537.94 | 538.32 |

The coefficients differ by a near-constant factor: logit/probit is 1.58 to 1.62 here. That's the familiar rule of thumb of about 1.6, which matches the slopes of the two inverse links near their centre. The ratio of the error SDs, $\pi/\sqrt 3 \approx 1.81$, matches the tails instead. The fitted probabilities are almost indistinguishable:

![Fitted probabilities under three links](ucla_links.png)

The links put coefficients on different scales, so **don't compare raw coefficients across links**. Compare fitted probabilities. Link choice usually matters only in the tails, or when the link carries meaning of its own.

## Modelling concerns

- **Separation.** If a covariate or combination of covariates perfectly predicts the outcome, the MLE is infinite. statsmodels warns (`PerfectSeparationWarning`) and the standard errors explode. Remedies: drop or collapse the offending level, or penalize (`fit_regularized`, or Firth's correction outside statsmodels).
- **Rare events.** The MLE of a logit is biased away from zero in small samples with few events, and the Wald test is unreliable there. Prefer likelihood-ratio tests and profile intervals.
- **Dispersion.** A Bernoulli outcome has no free dispersion: $\phi = 1$ is forced, and "overdispersion" in ungrouped binary data is really unmodelled heterogeneity or clustering. Grouped binomial and Poisson outcomes *can* be overdispersed: estimate the scale (`fit(scale="X2")`), switch to a negative binomial, or use robust or cluster-robust covariances.
- **Link misspecification** rarely moves fitted probabilities in the middle of the data, but it can change extrapolations and tail predictions.
- **Independence.** The model-based covariance assumes observations are independent. Repeated measures on the same person, or people in the same clinic, violate that, and the model-based standard errors are then too small.

## Offsets and exposures

Many outcomes are counted over a window that differs between units: infections per patient over different lengths of stay, claims per policy over different terms. A patient observed for 30 days has more chances for an event than one observed for 3. If you compare their raw counts, you're comparing follow-up time as much as risk.

An **offset** handles this. It's a covariate whose coefficient is fixed at 1: $\eta_i = x_i^\top\beta + o_i$. The common case is an **exposure**. If unit $i$ is observed for time $t_i$ and events arrive at rate $\lambda_i = \exp(x_i^\top\beta)$, then

$$
E[y_i] = t_i\,\lambda_i \quad\Longrightarrow\quad \log E[y_i] = \log t_i + x_i^\top\beta ,
$$

and $\beta$ describes the *rate*, not the count. In statsmodels, `exposure=t` and `offset=np.log(t)` fit the same model. The difference is bookkeeping: `predict` re-applies the exposure you pass, or the fitted exposures if you pass nothing. You get expected *counts*. To get *rates*, predict at `exposure=1`.

### Ignoring an exposure is omitted-variable bias

If exposure is unrelated to $x$, dropping it only shifts the intercept. If it's correlated with $x$, $\log t$ is an omitted confounder. The simulation below gives units with high $x$ longer follow-up ($\log t = 0.6x + \text{noise}$), with a true rate effect $\beta_x = 0.3$:

```python
rng = np.random.default_rng(2026)
x = rng.normal(size=2000)
t = np.exp(0.6 * x + rng.normal(scale=0.5, size=2000))
y = rng.poisson(t * np.exp(-1.0 + 0.3 * x))
sim = pd.DataFrame(dict(y=y, x=x, t=t, logt=np.log(t)))

pois = sm.families.Poisson()
with_exposure = smf.glm("y ~ x", sim, family=pois, exposure=sim["t"]).fit()
free_logt     = smf.glm("y ~ x + logt", sim, family=pois).fit()
ignored       = smf.glm("y ~ x", sim, family=pois).fit()
```

![Rate effect under three treatments of exposure](offset_bias.png)

Ignoring the exposure triples the estimate (0.976). The model still describes *counts* correctly, but $\beta_x$ is no longer a rate effect: it absorbs $0.6 \times 1 = 0.6$ from the exposure path.

### Testing the offset

Fixing a coefficient at 1 is an assumption: events scale proportionally with time at risk. Entering $\log t$ as a free covariate turns that assumption into a hypothesis, $H_0\colon \gamma_{\log t} = 1$:

```python
free_logt.t_test("logt = 1")
```

Here $\hat\gamma = 1.011$ (SE 0.057, $p = 0.85$), so the offset is supported. A $\hat\gamma$ well below 1 means events don't scale proportionally with time (risk concentrated early, depletion of susceptibles), and fixing it at 1 would be a modelling error.

### Binary outcomes with varying exposure: use cloglog

Often the outcome is "any event during follow-up" rather than a count. Under a Poisson process with rate $\lambda_i$,

$$
P(y_i = 1) = 1 - \exp(-\lambda_i t_i)
\quad\Longleftrightarrow\quad
\log\{-\log(1 - p_i)\} = \log t_i + x_i^\top\beta .
$$

This is a cloglog GLM with offset $\log t_i$, and it's exact. The same offset under a logit link has no such derivation:

```python
lam = np.exp(-1.0 + 0.3 * x)
event = (rng.uniform(size=2000) < 1 - np.exp(-lam * t)).astype(int)
X = sm.add_constant(x)
cloglog = sm.GLM(event, X, family=sm.families.Binomial(sm.families.links.CLogLog()),
                 offset=np.log(t)).fit()
logit   = sm.GLM(event, X, family=sm.families.Binomial(), offset=np.log(t)).fit()
```

| | intercept | $\beta_x$ | AIC |
|---|---|---|---|
| truth | −1.000 | 0.300 | |
| cloglog + $\log t$ offset | −1.000 | 0.292 | 2047.3 |
| logit + $\log t$ offset | −0.712 | 0.573 | 2056.0 |

The logit estimate doesn't correspond to any parameter of the generating model. In the cloglog model, $\beta$ is a log *hazard* ratio: this is the discrete-time analogue of a proportional hazards model.

## Takeaways

- A GLM keeps a linear predictor but maps it to the mean through a link, with a variance that matches the outcome.
- Estimation only uses the mean and variance functions.
- Coefficients aren't comparable across links. Fitted probabilities are.
- An exposure is a confounder whenever it correlates with a covariate. Use `exposure=`, test the offset when in doubt, and remember that `predict` returns counts at the fitted exposures.
- A binary outcome over a varying window is a cloglog model with a $\log t$ offset.

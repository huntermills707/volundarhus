+++
draft = false
math = true
date = 2026-12-19T08:00:00-08:00
title = 'Categorical Outcomes, Part 2: Marginal Effects, Done Properly'
seoTitle = 'Marginal Effects for GLMs in statsmodels: AME, MEM, Delta Method'
description = "AME vs MEM vs effects at representative values, discrete changes, the delta method by hand, and what get_margeff does with offsets and exposures."
abstract = 'Part 2 of a tutorial series on categorical outcomes in statsmodels. Coefficients of nonlinear models are on the wrong scale for most questions, so this post defines the marginal effects that are on the right one: individual effects, average marginal effects, effects at the means and at representative values, and discrete changes for indicators. It derives the delta-method standard error of an AME by hand and checks it against statsmodels, then shows that get_margeff on a model with an exposure reports the effect on the rate rather than on the expected count.'
slug = ''
authors = ['Hunter Mills']
tags = ['python', 'statistics', 'statsmodels', 'marginal-effects', 'categorical-data']
categories = ['Data Science']
externalLink = ''
series = ['Categorical Outcomes in statsmodels']
+++

[Part 1]({{< ref "cat_outcomes_glm" >}}) fit a logit for whether a student is at least somewhat likely to apply to graduate school and found a GPA coefficient of 0.548. That means a unit of GPA adds 0.548 to the log-odds of applying. It's a correct statement that almost nobody can use. An admissions office wants to know how much the *probability* of applying moves, and for which students.

The link function is what makes GLMs work, and it's also what makes their coefficients hard to read. On the probability scale, the effect of GPA depends on where a student starts. Marginal effects translate a fitted model back onto the scale of the outcome. This post defines them, derives their standard errors, and shows where `get_margeff` needs care. My earlier posts on [smmargins]({{< ref "smmargins" >}}) and [pymargins]({{< ref "pymargins_package" >}}) cover general-purpose tooling. Here the focus is what statsmodels does itself.

## Definitions

Take a single-index model $\mu(x;\beta) = F(x^\top\beta)$ with $f = F'$. For a logit, $F$ is the logistic CDF. The **individual marginal effect** of a continuous covariate $x_k$ for unit $i$ is

$$
\mathrm{ME}_{ik} = \frac{\partial \mu(x_i;\beta)}{\partial x_{ik}} = f(x_i^\top\beta)\,\beta_k .
$$

It varies across units because $f$ does. Three summaries are standard:

$$
\begin{aligned}
\text{AME}_k &= \frac1n\sum_{i=1}^n f(x_i^\top\beta)\,\beta_k
  && \text{average marginal effect (\texttt{at="overall"})}\\
\text{MEM}_k &= f(\bar x^\top\beta)\,\beta_k
  && \text{effect at the means (\texttt{at="mean"})}\\
\text{MER}_k(x^\ast) &= f(x^{\ast\top}\beta)\,\beta_k
  && \text{effect at a representative profile (\texttt{atexog=})}
\end{aligned}
$$

Because $f$ is nonlinear, $\frac1n\sum_i f(x_i^\top\beta) \neq f(\bar x^\top\beta)$ (Jensen's inequality). AME and MEM are different estimands, not two estimates of the same thing.

For an indicator $d$, a derivative is the wrong object, because $d$ never takes values between 0 and 1. The **discrete change** is

$$
\Delta_{i} = F\bigl(x_{i,(d=1)}^\top\beta\bigr) - F\bigl(x_{i,(d=0)}^\top\beta\bigr),
$$

averaged over units (`dummy=True`). `count=True` does the same for a +1 change in a count covariate. `method="eydx"`, `"dyex"` and `"eyex"` give semi-elasticities and elasticities.

## Example: one GPA effect, several answers

```python
# df: the UCLA data from Part 1, with applied = (apply != "unlikely")
res = smf.logit("applied ~ pared + public + gpa", df).fit()
res.get_margeff(at="overall").summary_frame()   # AME
res.get_margeff(at="mean").summary_frame()      # MEM
res.get_margeff(at="overall", dummy=True).summary_frame()
```

| | AME | MEM | AME, `dummy=True` |
|---|---|---|---|
| pared | 0.2489 (0.0655) | 0.2623 (0.0738) | **0.2547** (0.0668) |
| public | −0.0471 (0.0716) | −0.0496 (0.0756) | **−0.0466** (0.0700) |
| gpa | 0.1288 (0.0628) | 0.1357 (0.0674) | 0.1288 (0.0628) |

A point of GPA raises the probability of being at least somewhat likely to apply by 12.9 points on average. The MEM, 13.6, is the effect for a student with `pared = 0.16` and `public = 0.14`, the sample means, which no actual student has. For the indicators, report the `dummy=True` column: it's what happens when you flip the indicator, not the tangent at a fractional value.

The effect is a function of where you evaluate it, not a single number:

![Adjusted predictions and marginal effects across GPA for pared = 0 and 1](slopes_on_curve.png)

For students whose parents went to graduate school, the GPA effect *shrinks* as GPA rises, because their probabilities are already past 0.5, where the logistic density peaks. The 400 individual effects form a skewed distribution, and the two summaries sit in different places:

![Distribution of individual effects with AME and MEM](individual_effects.png)

## The delta method, by hand

A marginal effect is estimated, so it needs a standard error. An AME is a smooth function $h(\hat\beta)$ of the estimates. A first-order expansion gives

$$
h(\hat\beta) \approx h(\beta) + G\,(\hat\beta - \beta), \qquad
\widehat{\operatorname{Var}}\bigl[h(\hat\beta)\bigr] = G\,\widehat V\,G^\top, \qquad
G = \left.\frac{\partial h}{\partial \beta^\top}\right|_{\hat\beta}.
$$

For the logit AME of $x_k$, with $p_i = F(x_i^\top\beta)$, $f_i = p_i(1-p_i)$ and $f'_i = f_i(1 - 2p_i)$:

$$
\frac{\partial\,\text{AME}_k}{\partial \beta_j}
= \frac1n\sum_i \Bigl[f'_i\,x_{ij}\,\beta_k + f_i\,\mathbf 1\{j = k\}\Bigr].
$$

```python
X, b = res.model.exog, res.params.to_numpy()
p = res.predict()
f, fprime = p * (1 - p), p * (1 - p) * (1 - 2 * p)
k = list(res.params.index).index("gpa")
G = (fprime[:, None] * X * b[k]).mean(0)
G[k] += f.mean()
se = np.sqrt(G @ res.cov_params().to_numpy() @ G)   # 0.06277
```

This matches `get_margeff` (0.06277) to five digits. statsmodels computes the effects analytically and the Jacobian $G$ numerically. Either way, the standard error is only as good as $\widehat V$. If the observations aren't independent, the formula is still right, but it needs a covariance matrix that accounts for the dependence.

## Offsets and exposures: name the scale

Part 1 modelled counts over varying follow-up with `exposure=`. With an exposure, the mean is $E[y_i] = t_i \exp(x_i^\top\beta)$, and there are two different "effects of $x$":

$$
\underbrace{\frac1n\sum_i \exp(x_i^\top\beta)\,\beta_k}_{\text{rate scale}}
\qquad\text{vs}\qquad
\underbrace{\frac1n\sum_i t_i\exp(x_i^\top\beta)\,\beta_k}_{\text{count scale, at observed exposure}} .
$$

They differ by a factor of the exposure. statsmodels handles the two parameterizations differently:

```python
rng = np.random.default_rng(7)
x = rng.normal(size=1500)
t = rng.uniform(0.5, 4.0, size=1500)               # follow-up time
y = rng.poisson(t * np.exp(-0.5 + 0.4 * x))

pois = sm.GLM(y, sm.add_constant(x), family=sm.families.Poisson(),
              exposure=t).fit()
pois.get_margeff().margeff        # 0.2653: the RATE scale (t = 1)

sm.GLM(y, sm.add_constant(x), family=sm.families.Poisson(),
       offset=np.log(t)).fit().get_margeff()
# NotImplementedError: Margins with offset are not available.
```

With `offset=`, `get_margeff` refuses. With `exposure=`, it returns the rate-scale effect *without saying so*. Here the count-scale AME at the observed exposures is 0.6016, more than twice as large.

![Count-scale AME as a function of exposure, against get_margeff](exposure_scale.png)

Neither number is wrong, but a reader who sees "the effect of $x$ on $y$" will assume the count scale. Compute the count-scale effect yourself from the closed form above, or with [pymargins]({{< ref "pymargins_package" >}}), and say which scale you're reporting.

## Modelling concerns

- **Interactions and transforms.** `get_margeff` differentiates with respect to each *column* of the design matrix. With `gpa + I(gpa**2)` or `gpa:pared`, the GPA effect needs the chain rule across columns, and the per-column derivatives `get_margeff` reports don't give the GPA effect. Use a formula-aware tool for those, or compute differences of `predict` yourself.
- **AME or MEM?** AME averages over the observed covariate distribution and doesn't require a hypothetical covariate profile. MEM depends on a profile that may not exist. Prefer AME, and MER at named, meaningful profiles.
- **Effects aren't causal by default.** A marginal effect is a derivative of a fitted conditional mean. It inherits all the confounding in the regression.
- **Delta-method validity.** The linearization is accurate when $h$ is close to linear over the sampling distribution of $\hat\beta$. With few events, or effects near the boundary (probabilities near 0 or 1), check against a bootstrap.

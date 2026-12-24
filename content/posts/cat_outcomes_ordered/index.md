+++
draft = false
math = true
date = 2026-12-21T08:00:00-08:00
title = 'Categorical Outcomes, Part 4: Ordinal Outcomes and OrderedModel'
seoTitle = 'Ordered Logit and Its Marginal Effects in statsmodels (OrderedModel)'
description = "Cumulative-link models in statsmodels: why ordered categories need their own model, thresholds, proportional odds, logit vs cloglog, and per-level marginal effects with OrderedModel."
abstract = 'Part 4 of a tutorial series on categorical outcomes in statsmodels covers ordinal outcomes with OrderedModel. It motivates the cumulative-link model as the middle ground between treating ordered categories as numbers and treating them as unordered, sets up the latent-variable model and the threshold parameterization, derives the per-level marginal effect and where the middle category changes sign (at the midpoint of the thresholds for symmetric links, but not for cloglog), shows how to compute these effects with get_margeff, and checks the proportional-odds assumption.'
slug = ''
authors = ['Hunter Mills']
tags = ['python', 'statistics', 'statsmodels', 'marginal-effects', 'categorical-data']
categories = ['Data Science']
externalLink = ''
series = ['Categorical Outcomes in statsmodels']
+++

Some categories come in order: a Likert item from *strongly disagree* to *strongly agree*, a tumour grade, pain rated none/mild/moderate/severe. The UCLA data from [Part 1]({{< ref "cat_outcomes_glm" >}}) is another example: students are *unlikely*, *somewhat likely* or *very likely* to apply to graduate school. Part 1 collapsed it to a binary outcome, which threw away the distinction between the two upper levels.

There are two easy ways to keep all three levels, and both are wrong in opposite directions:

- **Code the levels 1, 2, 3 and use linear regression.** This assumes the gaps are equal: moving from *unlikely* to *somewhat likely* counts the same as moving from *somewhat* to *very*. Nothing in the data says so. It also inherits every problem of the linear probability model from Part 1.
- **Treat them as unordered and use the [multinomial logit]({{< ref "cat_outcomes_mnlogit" >}}).** This ignores the order entirely. It spends $J-1$ coefficients per covariate and allows patterns the cumulative-link model rules out, such as a covariate that pushes people toward both extremes at once.

The **cumulative-link model** is the middle ground. It uses the order but not the spacing, with one coefficient per covariate. statsmodels implements it as `OrderedModel`.

## The latent-variable model

Recall from Part 1 that a binary logit or probit is a latent variable crossing one threshold. With ordered categories, the same latent variable crosses several. Let $y^\ast = x^\top\beta + \varepsilon$ with $\varepsilon \sim F$, and observe $y = j$ when $t_{j-1} < y^\ast \le t_j$, with $t_0 = -\infty$ and $t_J = \infty$. Then

$$
P(y \le j \mid x) = F(t_j - x^\top\beta), \qquad
P(y = j \mid x) = F(t_j - x^\top\beta) - F(t_{j-1} - x^\top\beta).
$$

The thresholds $t_j$ are estimated, so the spacing between levels is learned from the data rather than assumed. There is **no intercept**: a constant in $x$ isn't separately identified from the thresholds, and `OrderedModel` raises an error if you include one. A positive $\beta_k$ moves mass toward higher categories.

statsmodels keeps the thresholds ordered by estimating $t_1$ and then log-increments, $t_j = t_{j-1} + \exp(\delta_j)$. In the example below, the summary row `somewhat likely/very likely 0.7398` is $\delta_2$, so $t_2 = 2.2035 + e^{0.7398} = 4.299$. `model.transform_threshold_params(params)` returns the $t_j$.

With a logistic $F$, the cumulative log-odds are

$$
\log\frac{P(y \le j)}{P(y > j)} = t_j - x^\top\beta \quad\text{for every } j .
$$

That's the **proportional-odds** assumption: one $\beta$ shared by every cumulative split. In effect, it's $J-1$ binary logits constrained to have the same slopes.

![Latent logistic density, thresholds, and the shift from GPA 2.0 to 4.0](latent_thresholds.png)

## Per-level marginal effects

As with the multinomial logit, the coefficients don't directly tell you what happens to each level's probability. Differentiating $P(y = j)$ with $f = F'$ and $\eta = x^\top\beta$:

$$
\frac{\partial P(y = j)}{\partial x_k} = \bigl[f(t_{j-1} - \eta) - f(t_j - \eta)\bigr]\,\beta_k,
\qquad f(\pm\infty) = 0 .
$$

- **Lowest level:** $-f(t_1 - \eta)\,\beta_k$, always the opposite sign to $\beta_k$.
- **Highest level:** $+f(t_{J-1} - \eta)\,\beta_k$, always the same sign as $\beta_k$.
- **Middle levels:** the sign depends on where $\eta$ sits relative to the two thresholds.

For a symmetric, unimodal $f$ (logit, probit), $f(t_{j-1} - \eta) = f(t_j - \eta)$ exactly when $\eta = (t_{j-1} + t_j)/2$. That's where a middle level's effect changes sign. For the cloglog, $f(u) = \exp(u - e^u)$ is skewed, and the crossing moves:

![dP_j/d-eta for each level, logit and cloglog, at fitted thresholds](deriv_by_level.png)

The effects sum to zero across levels ($\sum_j \partial P_j/\partial x_k = 0$), so raising GPA moves mass out of *unlikely* and into the two higher levels.

## Example

{{< notice note "Version" >}}
`OrderedModel.get_margeff` requires statsmodels 0.16 or newer. Until 0.16 is released, install the development version: `pip install git+https://github.com/statsmodels/statsmodels`.
{{< /notice >}}

```python
from statsmodels.miscmodels.ordinal_model import OrderedModel

levels = ["unlikely", "somewhat likely", "very likely"]
df["apply"] = pd.Categorical(df["apply"], categories=levels, ordered=True)

mod = OrderedModel(df["apply"], df[["pared", "public", "gpa"]], distr="logit")
res = mod.fit(method="bfgs", disp=False)
me = res.get_margeff(dummy=True)          # AMEs, discrete change for indicators
me.margeff.shape                          # (3, 3): k_vars x k_levels
me.summary()                              # one block per level
```

| AME on $P(\cdot)$ | unlikely | somewhat likely | very likely |
|---|---|---|---|
| pared (discrete) | −0.251 (0.060) | +0.133 (0.028) | +0.118 (0.039) |
| public (discrete) | +0.014 (0.069) | −0.009 (0.044) | −0.005 (0.025) |
| gpa | −0.144 (0.059) | +0.090 (0.037) | +0.054 (0.024) |

![AMEs per level with 95% CIs](ame_by_level.png)

`get_margeff` returns the same `DiscreteMargins` object as `MNLogit`, so the options from [Part 2]({{< ref "cat_outcomes_margins" >}}) carry over: `at`, `method`, `atexog`, `dummy` and `count`. Continuous effects use the analytic derivative above. Dummy and count effects are differences of predicted probabilities. Standard errors come from the delta method. With the logit link, these estimates agree with R's `MASS::polr` followed by `marginaleffects`, which is a useful cross-check if you work in both languages.

Three pitfalls, all of which I hit while writing this:

- **Category order.** `pd.Categorical(df["apply"])` without `categories=` sorts alphabetically, which puts *somewhat likely* first. An ordinal model fit to the wrong order runs without complaint and is nonsense.
- **Default link.** `OrderedModel` defaults to `distr="probit"`. Say `distr="logit"` if you want proportional odds.
- **Other links.** Only the strings `"logit"` and `"probit"` are recognized. Anything else must be a scipy distribution, and it needs a `_pdf` for `get_margeff`. A typo such as `distr="cloglog"` is accepted and then fails much later with an unrelated shape error.

```python
from scipy import stats

class CLogLog(stats.rv_continuous):
    def _cdf(self, x): return -np.expm1(-np.exp(x))
    def _pdf(self, x): return np.exp(x - np.exp(x))
    def _ppf(self, q): return np.log(-np.log1p(-q))

res_cl = OrderedModel(df["apply"], df[["pared", "public", "gpa"]],
                      distr=CLogLog(name="cloglog")).fit(method="bfgs", disp=False)
```

The cloglog fit has AIC 729.5 against 727.0 for the logit. Its GPA effects, (−0.118, +0.047, +0.071), split the gain between the two upper levels differently: the asymmetric link pushes more of it into *very likely*.

## Is proportional odds plausible?

Proportional odds says the $J-1$ cumulative splits share their slopes. That suggests a direct check: fit one binary logit per split and compare. Under proportional odds, the slopes agree with the single ordinal $\beta$ (the thresholds absorb the intercepts):

![Ordinal coefficient vs one logit per split](prop_odds_check.png)

`pared` and `gpa` are consistent. `public` moves from −0.20 to +0.54 across splits, though its intervals are wide. statsmodels has no Brant test. This side-by-side check is the practical diagnostic, together with an informal AIC comparison against `MNLogit` (the two models aren't nested, so there's no likelihood-ratio test). If it fails for a covariate that matters, report the per-split logits or a nominal model.

## Offsets

`OrderedModel(..., offset=o)` shifts the latent location: $P(y \le j) = F(t_j - x^\top\beta - o)$. Uses include a known shift from a calibration study, or a fixed component estimated at an earlier stage. An ordinal outcome has no natural "exposure". The exception is a cloglog ordinal model of a grouped survival time, where $\log t$ plays the same role as in Part 1.

`get_margeff` raises `NotImplementedError` with an offset, as it does for a GLM. `MNLogit` doesn't accept an offset at all. The effect depends on which offset value you evaluate it at, and the method won't choose for you. Compute it from differences of `predict(offset=...)` at the offset you mean.

## Modelling concerns

- **Proportional odds** is a strong assumption. Check it as above.
- **Collapsing levels** changes thresholds but, under the model, not $\beta$. That's a cheap robustness check.
- **Heteroskedastic latent errors** (scale differing by group) look like non-proportional odds and bias $\beta$. Comparing $\beta$ across groups with different residual variance is a known trap.
- **Sparse extreme levels** give poorly determined thresholds. Here only 40 of 400 students are *very likely*.
- **Independence.** As with every model so far, the standard errors assume independent observations.

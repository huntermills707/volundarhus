+++
draft = false
math = true
date = 2026-12-23T08:00:00-08:00
title = 'Categorical Outcomes, Part 6: NominalGEE, OrdinalGEE and the Expanded Design'
seoTitle = 'NominalGEE and OrdinalGEE in statsmodels: Expanded Design and predict'
description = "How statsmodels fits clustered nominal and ordinal outcomes by expanding each observation into indicator rows, which working dependence to use, and how to get category probabilities with predict."
abstract = 'Part 6 of a tutorial series on categorical outcomes in statsmodels covers clustered nominal and ordinal outcomes with NominalGEE and OrdinalGEE. It motivates the indicator expansion that lets GEE handle a multicategory response, derives the two marginal models, the within-observation covariance and the global odds ratio working dependence, explains why the nominal global odds ratio is deprecated in favour of independence, shows the equivalences with MNLogit and OrderedModel, and walks through predict, including the negative probabilities OrdinalGEE can produce.'
slug = ''
authors = ['Hunter Mills']
tags = ['python', 'statistics', 'statsmodels', 'gee', 'categorical-data']
categories = ['Data Science']
externalLink = ''
series = ['Categorical Outcomes in statsmodels']
+++

[Part 5]({{< ref "cat_outcomes_gee" >}}) fit population-averaged models for binary and count outcomes measured repeatedly on the same subjects. Multicategory outcomes are measured repeatedly too: a pain score at every visit, a satisfaction rating each quarter, a commuter's mode choice on each trip. The models from [Part 3]({{< ref "cat_outcomes_mnlogit" >}}) and [Part 4]({{< ref "cat_outcomes_ordered" >}}) give the right mean structure, but they assume the visits are independent. Part 5 showed what that does to standard errors, especially for subject-level covariates.

GEE needs two things: a mean model, and a working covariance for the responses in a cluster. A multicategory response has no single mean or variance. Its distribution is a vector of $J$ probabilities. The trick is to **recode each response as a set of binary indicators**. Indicators have means and variances, so GEE can stack them and proceed as before. statsmodels implements this as `OrdinalGEE` and `NominalGEE`.

## Two marginal models

**Ordinal.** For categories $0, \dots, J-1$ and cutpoints $c = 0, \dots, J-2$, define $Y_{itc} = \mathbf 1\{y_{it} > c\}$ and model

$$
\operatorname{logit} P(y_{it} > c \mid x_{it}) = \theta_c + x_{it}^\top\beta .
$$

This is the cumulative logit of Part 4 written for the upper tail, so $\theta_c = -t_{c+1}$ and $\beta$ has the same sign. `OrdinalGEE` adds the cutpoint indicators `I(y>c)` itself. Don't pass a constant: it's perfectly collinear with the indicators, and unlike `OrderedModel`, `OrdinalGEE` doesn't reject it.

**Nominal.** For categories $j = 1, \dots, J-1$, with the **last** category $J$ as reference, define $Y_{itj} = \mathbf 1\{y_{it} = j\}$ and model

$$
P(y_{it} = j \mid x_{it}) = \frac{\exp(x_{it}^\top\beta_j)}{1 + \sum_{m<J}\exp(x_{it}^\top\beta_m)} .
$$

This is the multinomial logit of Part 3, with the last category as reference instead of the first. `NominalGEE` does **not** add intercepts. Pass `sm.add_constant(X)`, or every category's intercept is forced to zero.

## The expanded design

Each observation becomes $J-1$ rows. In the ordinal design, the rows share $x$ and differ in which cutpoint indicator is on. In the nominal design, the rows are block-diagonal, with one copy of $x$ per non-reference category:

![Expanded designs for OrdinalGEE and NominalGEE](expanded_design.png)

GEE then needs a covariance for the stacked indicators of a cluster. It has two parts.

**Within an observation** the indicators are deterministic functions of one $y_{it}$, so their covariance is known exactly from the marginal model:

$$
\begin{aligned}
\text{ordinal:}\quad & \operatorname{Cov}(Y_{itc}, Y_{itd}) = S_{\max(c,d)} - S_c S_d, && S_c = P(y_{it} > c),\\
\text{nominal:}\quad & \operatorname{Cov}(Y_{itj}, Y_{itk}) = P_j\,\mathbf 1\{j = k\} - P_j P_k .
\end{aligned}
$$

**Between observations** in a cluster, a working assumption is needed. Correlations are an awkward measure of association for binary variables, because their range depends on the margins. Odds ratios aren't constrained that way. The **global odds ratio** makes one assumption about every pair of indicators from different observations $s \neq t$:

$$
\psi = \frac{P(Y_{sc} = 1, Y_{td} = 1)\,P(Y_{sc} = 0, Y_{td} = 0)}{P(Y_{sc} = 1, Y_{td} = 0)\,P(Y_{sc} = 0, Y_{td} = 1)} .
$$

Given $\psi$ and the margins $a = P(Y_{sc} = 1)$ and $b = P(Y_{td} = 1)$, the joint probability is the root of a quadratic (Plackett):

$$
P(Y_{sc} = 1, Y_{td} = 1) = \frac{1 + (a + b)(\psi - 1) - \sqrt{\{1 + (a + b)(\psi - 1)\}^2 - 4\psi(\psi - 1)ab}}{2(\psi - 1)}, \quad \psi \neq 1 .
$$

$\psi$ is estimated from the data between mean updates.

### Ordinal: use GlobalOddsRatio("ordinal")

For ordered categories, "a high response at time $s$ goes with a high response at time $t$" is one coherent idea, and a single odds ratio across all cutpoint pairs is a reasonable working model. It isn't the only one: R's `multgee` package uses *local* odds ratios, which statsmodels doesn't have.

### Nominal: use NominalIndependence

For unordered categories, one odds ratio for every pair $(j, k)$ makes little sense, and in practice the implied working covariance is often not positive semidefinite. statsmodels deprecates `GlobalOddsRatio("nominal")`. It currently gives a `FutureWarning` and is scheduled to raise after 0.18. On the simulated data below, it projected a non-PSD working covariance 3,271 times and then raised `ValueError: array must not contain infs or NaNs`. With another seed, it ran to the iteration limit instead. The recommended setup is `NominalIndependence` (the default) with the robust covariance (the default). This is valid under any within-cluster dependence, because the sandwich doesn't need the working covariance to be right.

## Two equivalences

With independence working dependence, the estimating equations are the score equations of the independent-data models:

- `NominalGEE(..., cov_struct=NominalIndependence())` gives exactly the `MNLogit` estimates (after reordering the reference).
- `OrdinalGEE(..., cov_struct=OrdinalIndependence())` gives the `OrderedModel(distr="logit")` estimates, to the optimizer tolerance ($\sim 10^{-5}$), with $\theta_c = -t_c$.

So these GEE classes are the models of Parts 3 and 4 with clustering-aware standard errors, and, with a non-independence working structure, different weights.

## Example

{{< notice note "Version" >}}
The category-probability `predict` methods used here require statsmodels 0.16 or newer. Until 0.16 is released, install the development version: `pip install git+https://github.com/statsmodels/statsmodels`.
{{< /notice >}}

This uses the same simulated cohort as Part 5: 250 subjects, 4 visits, a within-subject covariate `x`, `time`, a subject-level treatment `trt`, and a random intercept with $\sigma_u = 1.5$. `yord` has 4 ordered levels and `ynom` has 3 nominal ones.

```python
from statsmodels.genmod.generalized_estimating_equations import NominalGEE, OrdinalGEE

X = df[["x", "time", "trt"]]
og = OrdinalGEE(df["yord"], X, df["id"],
                cov_struct=sm.cov_struct.GlobalOddsRatio("ordinal")).fit()
ng = NominalGEE(df["ynom"], sm.add_constant(X), df["id"]).fit()   # NominalIndependence
```

`OrdinalGEE` estimates a global odds ratio of 3.44. Next to `OrderedModel`, the coefficients barely move, but the uncertainty does:

| | `x` | `time` | `trt` |
|---|---|---|---|
| OrdinalGEE coef | 0.620 | 0.231 | 0.498 |
| OrderedModel coef | 0.580 | 0.227 | 0.492 |
| OrdinalGEE robust SE | 0.060 | 0.043 | **0.169** |
| OrderedModel naive SE | 0.062 | 0.052 | **0.116** |

![Coefficient intervals: OrderedModel vs OrdinalGEE](se_compare.png)

The robust SE for the subject-level `trt` is 46% larger. Its effective sample size is 250 subjects, not 1,000 visits. The within-subject `x` and `time` get slightly *smaller* SEs, because positive within-cluster correlation makes within-subject contrasts more precise. Clustering doesn't always mean wider intervals. It means *correct* ones.

## Category probabilities with predict

Because the model is fit on the expanded design, there are two kinds of "fitted value". `fittedvalues` is on the expanded scale: one indicator probability per expanded row, $P(y > c)$ or $P(y = j)$ for $j < J$. `predict` takes data with **one row per observation** and returns an $n \times J$ matrix of category probabilities, in the order of `endog_values`, like `MNLogit` and `OrderedModel`:

```python
new = pd.DataFrame({"x": [0.0, 1.0], "time": [0.0, 3.0], "trt": [0, 1]})
og.predict(new)                       # P(y = 0..3), rows sum to 1
og.predict(new, which="linear")       # theta_c + x'beta for each cutpoint
og.predict(new, offset=np.full(2, 0.5))
ng.predict(sm.add_constant(new, has_constant="add"))
```

| `og.predict(new)` | $P(y=0)$ | $P(y=1)$ | $P(y=2)$ | $P(y=3)$ |
|---|---|---|---|---|
| x = 0, time = 0, trt = 0 | 0.445 | 0.235 | 0.176 | 0.144 |
| x = 1, time = 3, trt = 1 | 0.116 | 0.142 | 0.235 | 0.507 |

An offset of 0.5 adds 0.5 to every cumulative logit: for the first row, $P(y > 0) = \operatorname{expit}(0.222 + 0.5) = 0.673$, so $P(y = 0)$ drops from 0.445 to 0.327. With a formula model, `predict` accepts a DataFrame and applies the formula. A single covariate can be passed as a 1-d array.

### The population-averaged target

These are **population-averaged** probabilities, $E_u[P(y = j \mid x, u)]$, not the probabilities for a subject with $u_i = 0$. The truth can be computed by integrating the random intercept out (Gauss–Hermite quadrature). It lies inside `OrdinalGEE`'s pointwise 95% bands at every time point and level. The bands come from the delta method on `predict`, using the robust covariance.

![Population-averaged category probabilities over time: truth vs OrdinalGEE](pa_probs_time.png)

### Negative probabilities

The threshold intercepts in `OrdinalGEE` are **not constrained** to decrease, unlike `OrderedModel`'s log-increment parameterization. Then

$$
P(y = j) = S_{j-1} - S_j = \operatorname{expit}(\theta_{j-1} + x^\top\beta) - \operatorname{expit}(\theta_j + x^\top\beta)
$$

is negative whenever $\theta_j > \theta_{j-1}$. With well-separated categories the fit won't do this. With sparse middle categories or extrapolation, it can. `predict` warns when it happens. Forcing $\theta_1 = \theta_0 + 0.3$:

```text
[[0.4447, -0.0723, 0.4835, 0.1441], ...]
ValueWarning: Some predicted probabilities are negative, because the intercepts of the thresholds ...
```

If you see this warning, check category counts and consider collapsing a sparse level.

## Offsets

Both classes accept `offset=` in the fit, as an offset on the expanded linear predictor. For `OrdinalGEE`, an offset of $o$ shifts every cumulative logit, as shown above. That's the clustered analogue of the latent shift from Part 4. `predict(offset=...)` takes one value per original observation.

## Modelling concerns

- **Number of clusters, not observations**, drives the sandwich (Part 5). Each subject here contributes up to $4(J-1)$ correlated rows.
- **Missingness** must be MCAR (possibly covariate-dependent) for unweighted GEE. With dropout that depends on earlier responses, use inverse-probability weights (`weights=`) or a likelihood-based model.
- **Proportional odds** is assumed across cutpoints in `OrdinalGEE` exactly as in `OrderedModel`. Check it the same way.
- **Population-averaged vs subject-specific**: the coefficients here are attenuated relative to the generating random-intercept model, by design. Don't compare them with mixed-model estimates.

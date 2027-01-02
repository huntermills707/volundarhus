+++
draft = false
math = true
date = 2026-12-28T08:00:00-08:00
title = 'Categorical Outcomes, Part 8: The Python marginaleffects Package'
seoTitle = 'Python marginaleffects for statsmodels: Predictions, Comparisons and Slopes'
description = "Use the Python marginaleffects package with statsmodels for adjusted predictions, counterfactual comparisons, average slopes, interactions, multinomial logits, and ordered models."
abstract = 'Part 8 of the categorical outcomes series introduces the Python marginaleffects package. It uses one tidy interface for adjusted predictions, comparisons, and slopes; reproduces statsmodels marginal effects for binary, nominal, and ordinal models; handles interactions through the model formula; and distinguishes subgroup averages from effects at a representative profile.'
slug = ''
authors = ['Hunter Mills']
tags = ['python', 'statistics', 'statsmodels', 'marginal-effects', 'categorical-data']
categories = ['Data Science']
externalLink = ''
series = ['Categorical Outcomes in statsmodels']
+++

The first seven posts used statsmodels itself. Its `get_margeff` works well for a straightforward average marginal effect, but nearby questions soon require design-matrix code: the GPA effect in a model with `gpa:pared`, the difference between GPA 2 and 4, or an effect averaged within a subgroup.

The Python [**marginaleffects**](https://marginaleffects.com/chapters/python.html) package provides a shared interface for those questions. It shares its design and vocabulary with the R package of the same name, works with statsmodels formula fits, and returns tidy Polars data frames. This post uses version 0.6.2:

```bash
pip install marginaleffects
```

## Three quantities, two levels of aggregation

The main functions ask three different questions:

| Function | Question |
|---|---|
| `predictions` | What is the predicted probability at these predictor values? |
| `comparisons` | How does the prediction change between two predictor values? |
| `slopes` | What is the derivative of the prediction with respect to a predictor? |

Each has an `avg_` variant. `predictions`, `comparisons`, and `slopes` return one estimate per row of the evaluation grid; `avg_predictions`, `avg_comparisons`, and `avg_slopes` aggregate those estimates. Thus `avg_slopes` computes the AME from [Part 2]({{< ref "cat_outcomes_margins" >}}), while `avg_comparisons` computes an average discrete change. For a binary predictor, `slopes` already uses a 1–0 contrast rather than a derivative.

All three use the fitted model's covariance for delta-method standard errors. The useful change is that predictor grids, contrasts, subgroup aggregation, and multicategory output all follow the same pattern.

## Start with the binary logit

Refit the UCLA model from Parts 1 and 2:

```python
import pandas as pd
import statsmodels.formula.api as smf
from marginaleffects import avg_comparisons, avg_slopes, datagrid, predictions

df = pd.read_stata("https://stats.oarc.ucla.edu/stat/data/ologit.dta")
df["applied"] = (df["apply"] != "unlikely").astype(int)
res = smf.logit("applied ~ pared + public + gpa", df).fit()

ame = avg_slopes(res)
```

| term | contrast | estimate | std. error |
|---|---|---|---|
| gpa | dY/dX | 0.1288 | 0.0628 |
| pared | 1 − 0 | 0.2547 | 0.0668 |
| public | 1 − 0 | −0.0466 | 0.0700 |

These match `res.get_margeff(at="overall", dummy=True)`. The package detects the 0/1 indicators and makes discrete changes without a separate `dummy=True` argument. Programmatic column names are snake case: `estimate`, `std_error`, `conf_low`, and `conf_high`.

The `pared` row is also an average comparison:

```python
avg_comparisons(res, variables={"pared": [0, 1]})
```

For adjusted predictions at named profiles, construct only the grid you want. Unspecified predictors default to their means or modes; setting `public=0` here makes the profile explicit:

```python
profiles = datagrid(res, gpa=[2, 3, 4], pared=[0, 1], public=0)
predictions(res, newdata=profiles)
```

| GPA | pared | predicted probability | 95% CI |
|---|---|---|---|
| 2 | 0 | 0.292 | 0.176–0.407 |
| 2 | 1 | 0.543 | 0.344–0.742 |
| 3 | 0 | 0.416 | 0.360–0.473 |
| 3 | 1 | 0.673 | 0.552–0.794 |
| 4 | 0 | 0.552 | 0.402–0.703 |
| 4 | 1 | 0.781 | 0.655–0.906 |

## Interactions need the formula, not one design column

Add a GPA-by-`pared` interaction:

```python
inter = smf.logit("applied ~ pared * gpa + public", df).fit()

avg_slopes(inter, variables="gpa")                 # overall AME
avg_slopes(inter, variables="gpa", by="pared")    # AME within each subgroup
```

The overall GPA AME is 0.128 (SE 0.063). Averaged within subgroups, it is 0.156 (0.068) for `pared = 0` and −0.022 (0.152) for `pared = 1`. The second interval is wide, so the near-zero point estimate should not be read as a precisely established absence of an association.

This is the chain rule applied to the whole formula. A native per-column derivative for `gpa` cannot include the `gpa:pared` column by itself. `marginaleffects` rebuilds the design matrix after changing GPA and differentiates the resulting prediction.

There is also an important distinction between the last two arguments:

- `by="pared"` computes unit-level slopes on the observed data, then averages them within each observed `pared` group.
- `newdata=datagrid(inter, pared=[0, 1])` evaluates slopes at two constructed profiles, with other predictors held at their means or modes. Use `slopes`, rather than `avg_slopes`, to retain one row per profile.

For a curve instead of a single profile, pass a grid to both `predictions` and `slopes`:

```python
import numpy as np
from marginaleffects import slopes

grid = datagrid(inter, gpa=np.linspace(2, 4, 100), pared=[0, 1], public=0)
pred = predictions(inter, newdata=grid)
trend = slopes(inter, variables="gpa", newdata=grid)
```

![Adjusted predictions and GPA slopes in an interaction model](interaction_effects.png)

The predicted probabilities remain similar for `pared = 1`, while they rise with GPA for `pared = 0`. The right panel reports the corresponding local slopes, including the interaction, rather than interpreting the interaction coefficient on its own.

## Multicategory models return a `group` column

The same calls work with `MNLogit`. Here is the party-identification model from [Part 3]({{< ref "cat_outcomes_mnlogit" >}}):

```python
import statsmodels.api as sm

party = sm.datasets.anes96.load_pandas().data
party["party"] = pd.cut(
    party["PID"], [-1, 1, 4, 6],
    labels=["Democrat", "Independent", "Republican"])
party["y"] = party["party"].cat.codes
mnl = smf.mnlogit("y ~ selfLR + age + educ + income", party).fit()

mnl_ame = avg_slopes(mnl, variables="selfLR")
```

| group | party | ideology AME | std. error |
|---|---|---|---|
| 0 | Democrat | −0.1531 | 0.0065 |
| 1 | Independent | −0.0121 | 0.0075 |
| 2 | Republican | +0.1653 | 0.0056 |

Again, these match `get_margeff`. The sign warning from Part 3 still applies: ideology has a positive coefficient for Independent versus Democrat, but its average effect on the Independent probability is slightly negative.

The Python package labels categories by position, not by the original category labels. Map them explicitly before plotting or joining:

```python
import polars as pl

party_labels = {"0": "Democrat", "1": "Independent", "2": "Republican"}
mnl_ame.with_columns(pl.col("group").replace_strict(party_labels))
```

## Ordered models: slopes and finite contrasts answer different questions

For an ordered outcome, use `OrderedModel.from_formula` and the same functions. There is no intercept in the formula because the thresholds absorb it:

```python
from statsmodels.miscmodels.ordinal_model import OrderedModel

levels = ["unlikely", "somewhat likely", "very likely"]
df["apply"] = pd.Categorical(df["apply"], categories=levels, ordered=True)
ordered = OrderedModel.from_formula(
    "apply ~ pared + public + gpa", data=df, distr="logit"
).fit(method="bfgs", disp=False)

ordered_ame = avg_slopes(ordered, variables="gpa")
ordered_contrast = avg_comparisons(ordered, variables={"gpa": [2, 4]})
```

The contrast is GPA 4 minus GPA 2, evaluated for every student and then averaged. It answers a different question from the local derivative:

| outcome level | GPA AME (SE) | average 4 − 2 difference (SE) |
|---|---|---|
| unlikely | −0.144 (0.059) | −0.286 (0.115) |
| somewhat likely | +0.090 (0.037) | +0.178 (0.070) |
| very likely | +0.054 (0.024) | +0.109 (0.049) |

The two-point differences are close to twice the AMEs here, but that is not an identity. The probability curves are nonlinear, and a finite change averages over the curve rather than multiplying its typical tangent.

Predictions make that nonlinearity visible:

```python
ordered_grid = datagrid(
    ordered, gpa=np.linspace(2, 4, 100), pared=0, public=0)
ordered_pred = predictions(ordered, newdata=ordered_grid)
```

![Ordered logit category probabilities across GPA](ordinal_predictions.png)

As in the multinomial output, `group` is 0, 1, 2 in category order. Use `UCLA_LEVELS` or another explicit mapping when presenting the results.

## Standard errors and model support

`vcov=True`, the default, uses the covariance stored in the fitted model. For heteroskedasticity-robust standard errors in a nonlinear statsmodels model, choose the covariance at fit time and then call the same effect function:

```python
res_hc3 = smf.logit(
    "applied ~ pared + public + gpa", df
).fit(cov_type="HC3")
avg_slopes(res_hc3, variables="gpa")
```

The GPA estimate is unchanged at 0.1288; its HC3 standard error is 0.0620, compared with 0.0628 under the model-based covariance. For clustered observations, the same principle applies: fit with the appropriate cluster covariance before computing the effect. The standard error of a prediction, comparison, or slope inherits that covariance through the delta method.

The package uses numerical derivatives, so small differences from statsmodels' analytic derivatives are expected. In the binary and multinomial examples here, both effects and standard errors agree with `get_margeff` to numerical precision. The ordered-model estimates also reproduce the values from [Part 4]({{< ref "cat_outcomes_ordered" >}}).

The Python port supports fewer model classes than its R counterpart. The formula-based statsmodels workflow shown here is the reliable starting point; consult the [package documentation](https://marginaleffects.com/man/python/slopes.html) for the current API and supported options.

## Where this fits in the series

Use statsmodels to specify and fit the outcome model. Use `get_margeff` when its per-column AME is exactly the estimand you need. Reach for `marginaleffects` when the question involves an interaction, a finite contrast, adjusted predictions on a grid, subgroup averaging, or tidy per-category output.

The vocabulary keeps the estimand visible: **predict** at a profile, **compare** two profiles, or take a **slope**; then decide whether to retain unit-level estimates or average them. That choice matters more than whether the final table came from a method on the fitted model or from a separate package.

All figures and numbers are reproduced by [`p8_python_marginaleffects.py`](https://github.com/huntermills707/volundarhus/blob/main/scripts/categorical_outcomes/p8_python_marginaleffects.py).

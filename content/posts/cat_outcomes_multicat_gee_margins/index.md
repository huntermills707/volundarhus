+++
draft = false
math = true
date = 2026-12-24T08:00:00-08:00
title = 'Categorical Outcomes, Part 7: Marginal Effects for Multicategory GEE'
seoTitle = 'NominalGEE and OrdinalGEE Marginal Effects in statsmodels'
description = "Per-category marginal effects with cluster-robust standard errors for clustered nominal and ordinal outcomes, using NominalGEE and OrdinalGEE in statsmodels."
abstract = 'The last part of a tutorial series on categorical outcomes in statsmodels brings marginal effects to clustered multicategory outcomes. NominalGEE.get_margeff and OrdinalGEE.get_margeff return per-category marginal effects with cluster-robust standard errors. The post derives them, shows that under independence they reproduce the MNLogit and OrderedModel effects, and gives a delta-method recipe for effects with an offset. It ends with limitations to know about and a summary of the series.'
slug = ''
authors = ['Hunter Mills']
tags = ['python', 'statistics', 'statsmodels', 'gee', 'marginal-effects', 'categorical-data']
categories = ['Data Science']
externalLink = ''
series = ['Categorical Outcomes in statsmodels']
+++

[Part 6]({{< ref "cat_outcomes_multicat_gee" >}}) fit clustered nominal and ordinal outcomes and showed that clustering mostly changes the standard errors, especially for subject-level covariates like a treatment arm. The coefficients still have the interpretation problems from [Part 3]({{< ref "cat_outcomes_mnlogit" >}}) and [Part 4]({{< ref "cat_outcomes_ordered" >}}): a multinomial coefficient's sign needn't match the sign of its effect on a probability, and an ordinal coefficient says nothing directly about the middle levels.

The fix is the same as in [Part 2]({{< ref "cat_outcomes_margins" >}}): report effects on each category's probability. What changes with clustered data is the covariance that goes into the delta method. Here it has to be the robust one, or the effect's standard error inherits every problem from [Part 5]({{< ref "cat_outcomes_gee" >}}). This post does that for both multicategory GEE models.

## NominalGEE: per-category effects

With the last category $J$ as reference and $\beta_J = 0$, the multinomial derivative from Part 3 is unchanged:

$$
\frac{\partial P_j(x)}{\partial x_k} = P_j(x)\Bigl(\beta_{jk} - \sum_{m=1}^{J} P_m(x)\,\beta_{mk}\Bigr), \qquad j = 1, \dots, J .
$$

AMEs average this over the sample. Discrete changes (`dummy=True`, `count=True`) are differences of the category probabilities from `predict`. The standard errors come from the delta method with the **robust** covariance:

$$
\widehat{\operatorname{Var}}(\widehat{\text{AME}}) = G\,\widehat V_{\text{robust}}\,G^\top,
\qquad \widehat V_{\text{robust}} = B^{-1} M B^{-1}.
$$

The result has the same layout as `MNLogit.get_margeff`: `margeff` has shape `(k_effects, J)`, and `summary()` prints one block per category. A binary response gives a single column, the effect on $P(\text{smallest category})$. For a 0/1 outcome that is $P(y = 0)$, so the sign is flipped relative to a binomial `GEE`.

### Example

{{< notice note "Version" >}}
`NominalGEE.get_margeff` with more than two categories requires statsmodels 0.16 or newer. Until 0.16 is released, install the development version: `pip install git+https://github.com/statsmodels/statsmodels`.
{{< /notice >}}

```python
ng = NominalGEE(df["ynom"], sm.add_constant(df[["x", "time", "trt"]]), df["id"]).fit()
me = ng.get_margeff(dummy=True)
me.margeff.shape        # (3, 3): k_effects x J
me.summary()
```

| AME on $P(\cdot)$ | $y = 0$ | $y = 1$ | $y = 2$ (ref.) |
|---|---|---|---|
| x | −0.053 (0.015) | +0.195 (0.014) | −0.142 (0.012) |
| time | −0.047 (0.011) | +0.003 (0.011) | +0.044 (0.010) |
| trt (discrete) | −0.000 (0.037) | +0.077 (0.038) | −0.077 (0.025) |

### Is this just MNLogit with clustered SEs?

Under `NominalIndependence`, yes, and that's reassuring rather than redundant. Part 6 noted that the point estimates match `MNLogit`. The effects therefore match exactly too, and the SEs equal MNLogit's cluster-robust SEs up to a small-sample factor (ratio 1.006 here). That makes a good check of your own pipeline:

```python
mnl = sm.MNLogit(df["ynom"], sm.add_constant(df[["x", "time", "trt"]]))
naive   = mnl.fit().get_margeff(dummy=True)
cluster = mnl.fit(cov_type="cluster", cov_kwds={"groups": df["id"]}).get_margeff(dummy=True)
```

The model-based (naive) SEs are not equivalent. For `trt`, which is constant within subject, they're 21% and 23% too small for $P(y = 0)$ and $P(y = 1)$, and 5% too small for the reference category. The within-subject `x` barely changes:

![Per-category AMEs: MNLogit naive SEs vs NominalGEE robust SEs](nominal_ame.png)

So why use `NominalGEE`? It gives you the same estimand with the same interface as `OrdinalGEE` and binomial GEE, plus GEE's options: `cov_type="bias_reduced"` for few clusters (Part 5), `weights=` for inverse-probability weighting under dropout, and `predict` and `get_margeff` that agree on the category order.

## OrdinalGEE: per-level effects

Part 6's cumulative model is $\operatorname{logit} P(y > c) = \theta_c + x^\top\beta$, so each level's probability is a difference of two neighbouring cutpoints. With $f$ the derivative of the inverse link,

$$
\frac{\partial P(y = j)}{\partial x_k} = \bigl\{f(\theta_{j-1} + x^\top\beta) - f(\theta_j + x^\top\beta)\bigr\}\,\beta_k, \qquad j = 0, \dots, J-1,
$$

where the $f$ terms for $\theta_{-1}$ and $\theta_{J-1}$ are zero. The lowest level's effect has the opposite sign to $\beta_k$ and the highest level's has the same sign. In between, the sign depends on $x$, as in Part 4.

{{< notice note "Version" >}}
`OrdinalGEE.get_margeff` with more than two categories requires statsmodels 0.16 or newer (the development version, as above). Check which you have: 0.15.0 runs without any warning and returns something else. It lists the threshold indicators `I(y>c)` as if they were covariates, and each covariate's number is $\partial P(y > c)/\partial x$ averaged over the cutpoints, not the effect on any level.
{{< /notice >}}

```python
og = OrdinalGEE(df["yord"], X, df["id"],
                cov_struct=sm.cov_struct.GlobalOddsRatio("ordinal")).fit()
me = og.get_margeff(dummy=True)
me.margeff.shape        # (3, 4): k_effects x J
me.summary()
```

| AME on $P(\cdot)$ | $y = 0$ | $y = 1$ | $y = 2$ | $y = 3$ |
|---|---|---|---|---|
| x | −0.123 (0.011) | −0.016 (0.004) | +0.031 (0.005) | +0.108 (0.010) |
| trt (discrete) | −0.099 (**0.034**) | −0.013 (0.005) | +0.025 (0.009) | +0.087 (**0.030**) |
| trt, OrderedModel naive | −0.099 (**0.023**) | −0.013 (0.004) | +0.025 (0.007) | +0.087 (**0.021**) |

The `trt` effects are nearly the same in both models, and each row sums to zero across levels. The cluster-robust `trt` SEs are 32% to 46% larger:

![Per-level AMEs: OrderedModel naive vs OrdinalGEE robust](ordinal_ame.png)

The `MNLogit` check has an ordinal twin. With `OrdinalIndependence` (the default), the effects match `OrderedModel`'s. The SEs are within 2.5% of its cluster-robust ones, not identical, because the two sandwiches use different information matrices.

## Offsets, one last time

Every multicategory `get_margeff` here refuses an offset: `NotImplementedError: Margins with offset are not available.` That's defensible. An effect "at the offset" requires choosing which offset (observed values, zero, a reference value), and the method shouldn't guess. Once you've chosen, the effect is a smooth function of the parameters, so the Part 2 recipe applies. Write the AMEs as $h(\theta, \beta)$ using `model.predict`, differentiate numerically, and sandwich the robust covariance:

```python
from statsmodels.tools.numdiff import approx_fprime

def per_level_ame(results, X, slopes=(), contrasts=(), offset=None, h=1e-5):
    """Per-level AMEs and delta-method SEs from any model whose
    predict(params, exog) returns one column per level."""
    X0 = X.to_numpy(float)
    pos = {c: i for i, c in enumerate(X.columns)}
    kwds = {} if offset is None else {"offset": offset}

    def probs(params, exog):
        return np.asarray(results.model.predict(params, exog=exog, **kwds))

    def ame(params):
        out = []
        for v in slopes:                       # derivative, central difference
            up, dn = X0.copy(), X0.copy()
            up[:, pos[v]] += h
            dn[:, pos[v]] -= h
            out.append(((probs(params, up) - probs(params, dn)) / (2 * h)).mean(0))
        for v in contrasts:                    # 0 -> 1 discrete change
            one, zero = X0.copy(), X0.copy()
            one[:, pos[v]], zero[:, pos[v]] = 1.0, 0.0
            out.append((probs(params, one) - probs(params, zero)).mean(0))
        return np.concatenate(out)

    p = results.params.to_numpy()
    J = approx_fprime(p, ame, centered=True)
    V = J @ results.cov_params().to_numpy() @ J.T
    return ame(p), np.sqrt(np.diag(V))

est, se = per_level_ame(og_offset, X, slopes=["x", "time"],
                        contrasts=["trt"], offset=my_offset)
```

Without an offset, it reproduces `og.get_margeff(dummy=True)` to $10^{-12}$ in the effects and $10^{-8}$ in the SEs, which is a good test before trusting it with one. As Part 2 showed, the *exposure* path in GLM and GEE doesn't refuse. It silently reports the rate scale.

## Limitations to know about

- **`get_prediction` doesn't work** for a multicategory `NominalGEE` or `OrdinalGEE`. It raises on new data. With no arguments, `NominalGEE` still raises and `OrdinalGEE` returns $P(y > c)$ on the expanded rows. Use `predict`.
- **The AME average ignores `weights=`.** The fit is weighted, but the effects are a plain mean over the observed rows. For a weighted average, use `np.average` in the recipe above.
- `OrdinalGEEResults.plot_distribution` uses the logistic function regardless of the link, and ignores offsets.
- **No local odds ratio working dependence**, as in R's `multgee`. `NominalGEE` has no valid non-independence option.
- **Inconsistent labels.** `GEEMargins.summary_frame()` labels its upper confidence bound `Cont. Int. Hi.`, where `DiscreteMargins` uses `Conf. Int. Hi.`. `NominalGEE` and `OrdinalGEE` label their blocks `y=0.0` where `MNLogit` and `OrderedModel` use `y=0`. Code that indexes one by name breaks on the other, so select columns by position.

## The series in one table

| outcome | independent data | clustered data (PA) | per-category effects |
|---|---|---|---|
| binary | `GLM(Binomial)`, `Logit` | `GEE(Binomial)` | `get_margeff` |
| count / rate | `GLM(Poisson, exposure=)` | `GEE(Poisson, exposure=)` | `get_margeff` (rate scale!) |
| nominal | `MNLogit` | `NominalGEE` + `NominalIndependence` | `get_margeff` |
| ordinal | `OrderedModel` | `OrdinalGEE` + `GlobalOddsRatio("ordinal")` | `get_margeff` |

The through-line of the series is to choose the mean model for the outcome, then interpret it on the probability scale. GLMs handle binary and count outcomes; `MNLogit` and `OrderedModel` add nominal and ordinal categories; GEE carries all four to clustered data with population-averaged estimands and robust uncertainty. In every case, coefficients are only the midpoint: report predicted probabilities or per-category effects, name the population and exposure scale, and check the assumptions behind the standard errors.

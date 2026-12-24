+++
draft = false
math = true
date = 2026-12-20T08:00:00-08:00
title = 'Categorical Outcomes, Part 3: Nominal Outcomes and the Multinomial Logit'
seoTitle = 'Multinomial Logit and Marginal Effects in statsmodels'
description = "MNLogit from the softmax up: why separate binary logits fall short, reference categories, IIA, why a positive coefficient can mean a falling probability, per-category marginal effects, and offsets."
abstract = 'Part 3 of a tutorial series on categorical outcomes in statsmodels covers unordered outcomes with MNLogit, using party identification in the 1996 ANES. It motivates the multinomial logit from the problems with fitting separate binary logits, derives the per-category marginal effect and shows why its sign can disagree with the coefficient, proves the effects sum to zero across categories, shows that the reference category changes coefficients but not probabilities or effects, and discusses IIA, sparse categories, and why MNLogit has no offset.'
slug = ''
authors = ['Hunter Mills']
tags = ['python', 'statistics', 'statsmodels', 'marginal-effects', 'categorical-data']
categories = ['Data Science']
externalLink = ''
series = ['Categorical Outcomes in statsmodels']
+++

Many outcomes have more than two values and no natural order: which party someone identifies with, how they commute, which of several diagnoses a patient receives. [Part 1]({{< ref "cat_outcomes_glm" >}}) handled two outcomes with a logit. [Part 2]({{< ref "cat_outcomes_margins" >}}) turned its coefficients into effects on probabilities. This post extends both to $J$ unordered categories.

## Why not several binary logits?

With three parties, an obvious approach is three separate logits: Democrat vs not, Independent vs not, Republican vs not. That has real problems:

- **The probabilities don't add up.** Three separately fitted models give three probabilities that needn't sum to 1 for any person.
- **The comparisons are muddled.** "Independent vs not" lumps Democrats and Republicans into one reference group. That's rarely the contrast you mean.
- **Information is wasted.** Each model ignores how the other categories are distributed, so the estimates are less precise than they could be.

The multinomial logit fits all $J$ categories in one likelihood, with probabilities that sum to 1 by construction. statsmodels calls it `MNLogit`.

## The model

For categories $j = 0, \dots, J-1$, with category 0 as the reference ($\beta_0 = 0$):

$$
P(y_i = j \mid x_i) = \frac{\exp(x_i^\top\beta_j)}{\sum_{m=0}^{J-1}\exp(x_i^\top\beta_m)},
\qquad
\log\frac{P(y_i = j)}{P(y_i = 0)} = x_i^\top\beta_j .
$$

This is the softmax function. With $J = 2$ it's exactly the binary logit from Part 1. There are $(J-1) \times K$ parameters. Each $\beta_j$ is a log odds ratio **against the reference**, not against "everything else".

## Random utility, and IIA

The softmax has a behavioural derivation. Suppose person $i$ gets utility $U_{ij} = x_i^\top\beta_j + \varepsilon_{ij}$ from option $j$ and picks the largest. If the $\varepsilon_{ij}$ are i.i.d. Gumbel, the choice probabilities are exactly the softmax above (McFadden). The same assumption implies **independence of irrelevant alternatives**:

$$
\frac{P(y_i = j)}{P(y_i = k)} = \exp\bigl\{x_i^\top(\beta_j - \beta_k)\bigr\},
$$

which doesn't depend on any other category. Adding or removing an alternative rescales all the others proportionally. When two categories are close substitutes, that's implausible. The textbook example is that adding a red bus to a car-vs-blue-bus choice should draw riders mostly from the blue bus, not proportionally from both existing options. statsmodels has no Hausman–McFadden test or nested logit, so if IIA is doubtful, fit the model on subsets of categories and compare the shared coefficients. If the categories have a natural order, an ordinal model is usually a better fit.

## Marginal effects, and why signs mislead

Differentiating the softmax,

$$
\frac{\partial P_j}{\partial x_k} = P_j\Bigl(\beta_{jk} - \sum_{m} P_m\,\beta_{mk}\Bigr) = P_j\bigl(\beta_{jk} - \bar\beta_k\bigr),
$$

where $\bar\beta_k$ is the probability-weighted average coefficient. Two consequences:

1. **The sign of $\partial P_j/\partial x_k$ is the sign of $\beta_{jk} - \bar\beta_k$, not of $\beta_{jk}$.** A positive coefficient only says category $j$ gains relative to the reference. If other categories gain faster, $P_j$ falls.
2. **Effects sum to zero across categories:** $\sum_j \partial P_j/\partial x_k = \partial(\sum_j P_j)/\partial x_k = 0$.

The marginal effects from Part 2 are no longer just a convenience. Here they're needed to get the direction right.

## Example: party identification in the 1996 ANES

The `anes96` dataset ships with statsmodels. I collapse the 7-point party ID into Democrat (strong and weak), Independent (both leaners and pure independents) and Republican, and model it on ideological self-placement (`selfLR`, 1 = extremely liberal to 7 = extremely conservative), age, education and income.

```python
df = sm.datasets.anes96.load_pandas().data
df["party"] = pd.cut(df["PID"], [-1, 1, 4, 6],
                     labels=["Democrat", "Independent", "Republican"])
df["y"] = df["party"].cat.codes                   # 0 = Democrat, the reference
res = smf.mnlogit("y ~ selfLR + age + educ + income", df).fit()
me = res.get_margeff()                            # at="overall": AMEs
me.margeff.shape                                  # (4, 3): k_vars x J
```

| selfLR | coefficient (vs Democrat) | AME on $P(\cdot)$ |
|---|---|---|
| Democrat | (reference) | −0.153 (0.007) |
| Independent | **+0.560** (0.074) | **−0.012** (0.008) |
| Republican | +1.409 (0.091) | +0.165 (0.006) |

Moving one point to the right makes being Independent *more* likely relative to being a Democrat ($\hat\beta = 0.56$). But Republican gains much faster, and on average $P(\text{Independent})$ falls slightly. Along the ideology scale it rises, then falls:

![Predicted party ID along ideology](probs_selflr.png)

Here are the per-category AMEs. Each row sums to zero: `me.margeff.sum(1)` is zero to machine precision.

![AMEs per category with 95% CIs](ame_by_category.png)

## The reference category is a parameterization

Refitting with Republican as the reference changes every coefficient: selfLR becomes $(-1.409, -0.849)$ for Democrat and Independent. The predicted probabilities and the marginal effects don't change: the largest absolute difference in predictions is $10^{-15}$. Choose the reference to make the coefficients readable, and report effects, which don't depend on it.

## Offsets: not available, and why you might want one

`MNLogit` takes no `offset`. A multinomial offset would be category-specific, $\log\{P_j/P_0\} = x^\top\beta_j + o_{ij}$. It arises with unequal choice-set sizes (log of the number of options aggregated into a category) or with outcome-dependent sampling (log sampling ratios). If you need one, use the **multinomial–Poisson equivalence**. Expand the data to one row per unit and category, fit a Poisson log-linear model with a unit fixed effect, category-specific slopes and the offsets $o_{ij}$, and the slope estimates equal the multinomial MLE. It's expensive for large $n$, but exact.

## Modelling concerns

- **Parameter count.** $(J-1)K$ grows fast. Sparse categories give unstable coefficients and quasi-separation. Collapse categories with a substantive rationale, not to fix convergence.
- **Ordered information thrown away.** Party ID is arguably ordinal (strong Democrat → strong Republican). A nominal model spends $J-1$ parameters per covariate to allow patterns that a proportional-odds model forbids. The hump in the Independent curve isn't one of them: ordinal models produce a hump for their middle category too. What an ordinal model rules out is a covariate that pushes people toward *both* extremes (polarization). Each covariate moves a single latent index, so its effects on the two end categories always have opposite signs.
- **Interpretation by effects.** Report per-category AMEs or predicted probabilities at named profiles. Raw coefficients invite exactly the sign error above.
- **Independence.** Like the GLMs before it, `MNLogit`'s standard errors assume independent observations.

+++
draft = false
date = '2026-12-26'
title = 'Small-Data MLOps, Part 3: Warm HPO Meets a Benchmark'
description = "Updates to small_ml_hpo: HoldoutSearch and CVSearch, XGBoost and neural-network support, GPU trials, and a drift benchmark of fresh, warm, and greedy HPO."
abstract = 'The small_ml_hpo roadmap now includes separate holdout and cross-validation search APIs, XGBoost and neural-network support, and GPU trials. A new repeated-snapshot benchmark asks whether warm and greedy HPO actually improve test loss or reduce search work as data drifts.'
slug = ''
authors = ['Hunter Mills']
tags = ['mlops', 'hyperparameter-optimization', 'machine-learning', 'python', 'mlflow', 'optuna', 'ray', 'scikit-learn']
categories = ['Data Science']
externalLink = ''
series = ['Small-Data MLOps']
+++

[GitHub Repo](https://github.com/huntermills707/small_ml_hpo)

## The roadmap got done; the assumptions got tested

In the [last post]({{< relref "small_ml_hpo_update" >}}), I rebuilt **small_ml_hpo** around a scikit-learn-style interface and external Ray, MLflow, and object-storage targets. The remaining roadmap is now implemented: clearer validation APIs, XGBoost and neural-network support, and GPU trials.

I also benchmarked the original premise. The short version: in this small preliminary test, warm search used less work at the same average test loss, while greedy cut search work much further with a small loss penalty.

## What changed

`HPOSearchCV` has been replaced by two classes that share the same session, history, tracking, and promotion machinery:

| Class | Trial score | Pruning |
| --- | --- | --- |
| `HoldoutSearch` | One train/validation split | ASHA, enabled by default for stepwise estimators |
| `CVSearch` | Mean over scikit-learn cross-validation folds | None |

`HoldoutSearch` defaults to the last 20% of the supplied rows as an ordered validation set, which suits temporal data. It also accepts an explicit split. `CVSearch` retains the usual `cv=` behavior, including stratified folds for classifiers. Parents can seed sessions across both classes.

A new **step adapter** layer defines how an estimator advances through training. Built-in adapters cover LightGBM and XGBoost, with a generic `partial_fit` fallback and a protocol for custom estimators. The `check_stepwise` utility tests patience, exact-length refits, prediction equivalence, and parameter preservation without Ray or MLflow.

Copyable **skorch** and **scikeras** recipes bring PyTorch and Keras into that interface, with one epoch per step. Their tests check that *N* steps reproduce an ordinary *N*-epoch fit under locked dependency versions.

Trials can now reserve whole or fractional GPUs, such as `resources_per_trial={"cpu": 2, "gpu": 0.5}`. Ray controls device visibility, supported estimators resolve an unset device on their internal trial clones, and MLflow records the devices actually used. Fractional reservations schedule trials but do not isolate GPU memory.

## The benchmark: does history help?

The benchmark compares refresh policies on repeated snapshots with identical data, folds, and sampler seeds:

| Dataset | Problem | Drift mechanism |
| --- | --- | --- |
| Bike Sharing Demand | Regression | Training, validation, and test move through later months |
| Electricity | Classification | Consecutive market windows move forward in time |
| Synthetic | Regression | A rotating signal and increasing noise |

Each dataset has ten seeds and nine snapshots. Snapshot zero initializes history; the next eight provide **240 paired comparisons per tuned arm and budget**. Test data always comes later and is used only for the reported loss.

The fresh arms use either half the budget for random startup trials (`fresh`, capped at ten) or only two (`fresh2`). The warm arms seed from the previous best (`warm_last`) or three configurations ranked across all earlier sessions (`warm_all`); greedy retrains the three best historical configurations without searching. They run at budgets of 5, 10, and 20 trials. LightGBM defaults and a fresh 60-trial search provide baselines.

Test loss is divided by the default model's loss on the same snapshot, so 0.98 means 2% lower loss than no search. The primary comparison was fixed before running: **`warm_all` against the better fresh-search arm at ten trials.**

## Results: less search, little average accuracy change

**These are preliminary numbers from a small test:** three datasets, ten seeds each, and one LightGBM search space.

At ten trials, `fresh2`—fresh search with two random startup trials—was the better fresh comparator:

| Policy | Mean relative test loss | Mean search rounds | Rounds vs. `fresh2` |
| --- | ---: | ---: | ---: |
| `fresh2` | 0.9843 | 720 | — |
| `warm_all` | 0.9842 | 463 | 35.7% fewer |
| `greedy` | 0.9870 | 336 | 53.4% fewer |

The paired `warm_all` minus `fresh2` difference was **-0.01 percentage points of default loss**, with a 95% bootstrap interval of **[-0.71, +0.65]**. Warm search used about 36% fewer rounds with no detectable average accuracy change. Greedy used 53% fewer, with an average relative loss about 0.003 higher than warm search.

Search rounds are a compute proxy, not wall-clock time. They include pruning and early stopping but exclude the final refit common to all policies.

### Results varied by dataset and budget

Negative differences below favor warm search over `fresh2` at ten trials:

| Dataset | Difference in percentage points of default loss | 95% bootstrap interval |
| --- | ---: | --- |
| Bike | +0.19 | [-1.14, +1.46] |
| Electricity | +0.97 | [-0.42, +2.25] |
| Synthetic | -1.19 | [-1.91, -0.46] |

The average benefit came from synthetic data. At twenty trials, the overall difference remained near zero, but warm search improved on electricity and did worse on bike. At five trials, warm search was 0.58 points worse on average; three historical seeds left little of that tiny budget for exploration.

The fresh 60-trial reference produced only modest average gains over defaults and was not uniformly better than smaller searches. More trials can improve validation selection without improving future test loss.

The intervals resample seeds within these datasets. They describe search variability in this test, not a universal estimate for tabular learning.

## What I take from it

- **Warm HPO is a resource-allocation tool.** It can reduce search work, but history still has to earn its budget on each data stream.
- **Greedy is worth testing when cost matters.** Here it gave a large reduction in search work for a small average loss penalty.
- **Fresh search remains the exploration baseline.** It is especially useful for initial training and deliberate resets.
- **Evaluate refresh policies out of time against defaults.** Validation scores alone do not answer the operational question.

## From template toward a package

The repository is already installable as `hpo-template`. I would like to explore turning it into a more fully supported package with versioned releases, a public-API stability policy, rendered documentation, and a clear contract for third-party adapters. Keeping the benchmark runnable alongside it would help measure policy regressions as the package grows.

The code, recipes, deployment environment, and benchmark harness are in the [small_ml_hpo repository](https://github.com/huntermills707/small_ml_hpo).

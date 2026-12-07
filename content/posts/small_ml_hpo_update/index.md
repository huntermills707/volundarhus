+++
draft = false
date = '2026-12-06'
title = 'Small-Data MLOps, Part 2: A scikit-learn Interface and Real Deployment Targets'
description = "Updates to small_ml_hpo: an sklearn-style search estimator, support for external Ray/MLflow deployments and S3 object stores, and what's next."
abstract = 'A week after the first release, small_ml_hpo has been rebuilt around a scikit-learn style search estimator, and the same code now targets local runs, Ray clusters, MLflow servers, and S3-API object stores. XGBoost, PyTorch, Keras, and GPU support are next.'
slug = ''
authors = ['Hunter Mills']
tags = ['mlops', 'hyperparameter-optimization', 'machine-learning', 'python', 'mlflow', 'optuna', 'ray', 'scikit-learn']
categories = ['Data Science']
externalLink = ''
series = ['Small-Data MLOps']
+++

[GitHub Repo](https://github.com/huntermills707/small_ml_hpo)

## A week of rebuilding the front door

Last week I wrote about [small_ml_hpo]({{< relref "small_data_hpo" >}}), a small-data MLOps template with fresh, warm, and greedy hyperparameter optimization, champion-challenger promotion, and MLflow tracking. The ideas held up, but the interface didn't. The original version was driven by a CLI and a `user_config.py` file full of template-specific concepts: loaders, hooks, split configs, a custom `Param` search space. It worked, but using it meant learning my configuration language before you could use the actual machinery.

So I tore out the front end and rebuilt it around an interface people already know. The CLI, `user_config.py`, and the custom config classes are gone. In their place is `HPOSearchCV`, a scikit-learn style search estimator that behaves like `GridSearchCV` or Optuna's `OptunaSearchCV`, with the fresh/warm/greedy session machinery underneath. Along the way, the template also grew the deployment story it was missing: shared artifact storage, S3-API object stores, remote Ray clusters, and external MLflow servers.

This post walks through what changed and where the project is heading.

## The scikit-learn interface

The public flow now reads like a scikit-learn search: load data, split it, define a pipeline and a search space, `fit` a search object, score on held-out data, inspect results. This exact script runs in the test suite:

```python
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from optuna.distributions import FloatDistribution, IntDistribution
from sklearn.model_selection import PredefinedSplit
from sklearn.preprocessing import StandardScaler

from hpo_template import HPOSearchCV, StepwisePipeline

# Load and split your data (here: synthetic).
rng = np.random.default_rng(0)
X = pd.DataFrame({"x1": rng.normal(size=400), "x2": rng.normal(size=400)})
y = 2 * X["x1"] + X["x2"] + rng.normal(scale=0.1, size=400)
X_train, X_test = X.iloc[:320], X.iloc[320:]
y_train, y_test = y.iloc[:320], y.iloc[320:]

# One validation split (the last 20% of the training rows) enables pruning.
fold = np.full(len(X_train), -1)
fold[-64:] = 0

# Define the pipeline and the search space.
estimator = StepwisePipeline([
    ("scale", StandardScaler()),
    ("model", LGBMRegressor(n_estimators=100, verbosity=-1)),
])
param_distributions = {
    "model__learning_rate": FloatDistribution(0.01, 0.3, log=True),
    "model__num_leaves": IntDistribution(8, 64),
}

# One fit runs one HPO session.
search = HPOSearchCV(
    estimator,
    param_distributions,
    cv=PredefinedSplit(fold),
    scoring="neg_root_mean_squared_error",
    n_trials=4,
    enable_pruning=True,
    max_iter=100,
    random_state=0,
)
search.fit(X_train, y_train)

# Score on held-out data and inspect.
print(search.score(X_test, y_test))
search.summary()
```

The conventions are deliberately scikit-learn's, not mine:

- **`cv` and `scoring` are sklearn's.** `cv` accepts anything `check_cv` accepts: an integer, a splitter, or an iterable of index pairs. `scoring` accepts scorer names or scorer objects, greater-is-better, so error metrics use the negated scorers. The scorer drives ranking, pruning, seed selection, and promotion.
- **`random_state` follows the sklearn convention**: an int for a reproducible session, a `RandomState` instance that gets drawn from and advanced, or `None` to draw from NumPy's global state so unseeded sessions differ.
- **`__init__` only stores arguments**, so `get_params`/`set_params`/`clone` work and the search composes with sklearn tooling. All validation happens in `fit`, before anything is recorded in MLflow.
- **Fitted attributes look familiar**: `best_params_`, `best_score_`, `best_index_`, `cv_results_`, `best_estimator_`, plus `predict`/`predict_proba`/`transform` delegation to the refit estimator.

The template-specific parts sit where sklearn puts search parameters. `mode`, `parents`, `n_seeds`, `n_startup_trials`, and `gamma` control the fresh/warm/greedy session behavior from the first post. `parents` takes parent run IDs (strings), so chained searches work the same in one process or across processes:

```python
s1 = HPOSearchCV(estimator, param_distributions, ...).fit(X_train, y_train)
s2 = HPOSearchCV(estimator, param_distributions, ...,
                 mode="warm", parents=[s1.parent_run_id_],
                 n_seeds=3, n_startup_trials=2, n_trials=8).fit(X_train, y_train)
s3 = HPOSearchCV(estimator, param_distributions, ...,
                 mode="greedy", parents=[s2.parent_run_id_],
                 n_seeds=3).fit(X_train, y_train)
```

Promotion stays explicit. `fit` never touches the registry; `promote` is a separate call:

```python
search.fit(X_train, y_train)
search.promote(X_test, y_test)   # refit, compare, register
```

### Pruning without hiding the estimator

The one genuinely new concept is `StepwisePipeline`, and it exists to make ASHA pruning work without the search ever touching the estimator's own settings. A `StepwisePipeline` whose final step trains step by step (LightGBM's sklearn estimators, one step per boosting round, or anything with `partial_fit`) can report a validation score after every step, which is what ASHA needs to compare trials at successive budgets.

The important design rule: `max_iter` is ASHA's step budget, not an estimator setting. The search never rewrites the final estimator's parameters, so a fixed or searched `n_estimators` is honored. The step with the best validation score becomes the trial's *training length*, and the refit trains for exactly that many steps. Pruning requires a single validation split (a `PredefinedSplit` or a one-split `ShuffleSplit`), which is how ASHA is normally used; with multi-fold CV you run with `enable_pruning=False` and nothing gets pruned.

Classification works the way you'd expect too: stratified folds for integer `cv`, scorers like `roc_auc` and `f1_macro`, `classes_` on the fitted search, and original label values preserved all the way through the registry.

## Multiple Ray/MLflow deployments and object stores

The first version implicitly assumed everything lived on one machine: local SQLite tracking, local artifact storage, a local Ray instance. That's fine for a demo and wrong for a template, so the search now takes explicit deployment parameters, and the demo takes the same targets from environment variables (`MLFLOW_TRACKING_URI`, `RAY_STORAGE`, `RAY_ADDRESS`) — nothing in the code names a platform.

Three storage and placement parameters do the work:

- **`tracking_uri`**: any MLflow tracking store, from a local SQLite file to a production tracking server.
- **`artifact_location`**: where MLflow puts artifacts (the trials table, the models `promote` logs). Plain paths, `file:` URIs, and `s3://` URIs against AWS or any S3-compatible service work out of the box; the endpoint and credentials come from the standard AWS environment and credential chain, never from the URI.
- **`storage_path`**: where Ray Tune writes per-trial results, with the same URI support. This matters as soon as more than one node runs trials: per-trial results have to land somewhere every node can read. The template warns when several nodes are alive but trial results point at local storage.

Add **`ray_address`** (which Ray instance trials run on: `None` for local, `"auto"` or a head address to join a cluster) and **`max_concurrent_trials`** / **`resources_per_trial`** (how many trials run at once and what each reserves), and the same session code covers the whole range from a laptop to a multi-node cluster:

```python
search = HPOSearchCV(
    estimator,
    param_distributions,
    tracking_uri="http://mlflow.internal:5000",
    artifact_location="s3://mlflow/hpo",
    storage_path="s3://ray-results/hpo",
    ray_address="auto",
    max_concurrent_trials=8,
    resources_per_trial={"cpu": 2, "memory": "4GB"},
)
```

Before anything is recorded, `fit` connects to Ray and checks that some alive node can actually fit one trial's reservation — a request no node can satisfy fails immediately instead of queueing forever. Each trial's native thread pools are capped at its reserved CPU count so concurrent trials don't oversubscribe a node.

Here is how the pieces fit together in a distributed session:

{{< mermaid >}}
flowchart TD
    SEARCH("HPOSearchCV.fit<br/>on the driver")
    subgraph RAY["Ray cluster"]
        T1("trial actor")
        T2("trial actor")
    end
    MLFLOW["MLflow tracking server"]
    OBJ[("Object storage")]
    SEARCH <-->|"ray_address / fit performance"| RAY
    SEARCH -->|"tracking_uri"| MLFLOW
    RAY -->|"storage_path: trial results"| OBJ
    MLFLOW -->|"artifact_location: trials table, promoted models"| OBJ
{{< /mermaid >}}

Each piece is independently replaceable: the tracking store, the cluster, and the buckets can live on one laptop or on three different services, and the session code doesn't change.

## From demo toward template

The through-line of all these changes is a shift in what the repo *is*. The first version was a demo with reusable ideas; this version is closer to a template with a demo attached:

- The library API is the product. The demo is one consumer of it, written the way a user would write their own script, and the README quickstart is executed verbatim by the test suite.
- Deployment is configuration. Targets are described by parameters and environment variables; nothing platform-specific leaks into the library.
- The sharp edges are documented rather than implied: the credential-forwarding behavior of Ray Tune (trial actors receive the driver's `AWS_*` variables, so scope your keys), the untested-extension-point status of non-S3 storage backends, and a migration guide for tracking stores written by the old CLI template.
- It's MIT licensed, so treating it as a starting point is the intended use.

## What's next

The fresh/warm/greedy session machinery, seed selection, promotion, and tracking are model-agnostic in design but LightGBM-and-sklearn in implementation. That's the next boundary to push:

- **XGBoost** is the natural first step: its sklearn estimators train step by step like LightGBM's, so it should slot into `StepwisePipeline` and the existing pruning story with a modest amount of backend work.
- **PyTorch and Keras** are the more interesting test. A small neural network still fits the "one machine per trial" constraint, but training-length selection, refitting, and serialization all look different for iterative neural training than for boosted trees. Getting these right is what will turn the LightGBM-specific pieces into a real model-backend interface.
- **GPU support** comes with the neural models. Ray can already request GPUs for trials, but the template currently rejects `gpu` in `resources_per_trial` outright — a deliberate stub rather than a silent misconfiguration. Supporting GPUs means GPU-aware resource requests, training parameters, and serialization in the backend, and it matters most once PyTorch and Keras models are in the picture. For small tabular models, CPU trials will probably stay the right default.

## Takeaways

The algorithms from the first post didn't change: fresh searches maximize exploration, warm searches spend part of the budget rediscovering what worked, greedy retraining keeps only the cheapest part of the loop, and a challenger still has to beat the champion on current held-out data. What changed is everything around them.

An HPO template earns adoption by feeling familiar, so the interface is now sklearn's. Deployment support earns trust by being explicit, so the credential behavior and the untested extension points are documented rather than implied. And the demo earns its keep by being a consumer of the library, not a parallel implementation of it.

The code and the walkthrough are in the [small_ml_hpo repository](https://github.com/huntermills707/small_ml_hpo). If you tried the CLI version and bounced off the configuration, this is a good time for another look.

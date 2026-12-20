"""Post 6: NominalGEE and OrdinalGEE, the expanded design, and predict."""

import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.special import expit
from statsmodels.genmod.generalized_estimating_equations import (NominalGEE,
                                                                 OrdinalGEE)
from statsmodels.miscmodels.ordinal_model import OrderedModel

from _common import (AQUA, BLUE, GRID, NEUTRAL, ORANGE, SURFACE, TEXT,
                     TEXT_2, YELLOW, plt, save, sim_clustered)

BUNDLE = "cat_outcomes_multicat_gee"
SIGMA_U = 1.5
LEVEL_COLORS = [BLUE, AQUA, YELLOW, ORANGE]

df = sim_clustered(sigma_u=SIGMA_U)
X = df[["x", "time", "trt"]]

# --- Figure 1: the expanded designs, drawn ------------------------------
# three categories; every level must appear, because both models infer the
# categories from the data. Only the first two observations are drawn.
toy = pd.DataFrame({"y": [1, 2, 0], "x": [0.5, -1.2, 0.8], "g": [0, 0, 0]})
mo = OrdinalGEE(toy.y, toy[["x"]], toy.g)
mn = NominalGEE(toy.y, sm.add_constant(toy[["x"]]), toy.g)
fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.4),
                         gridspec_kw=dict(width_ratios=[5, 7]))
for ax, m, title in [(axes[0], mo, "OrdinalGEE: rows are cutpoints c"),
                     (axes[1], mn, "NominalGEE: rows are categories j < J")]:
    E = np.column_stack([m.endog, m.exog])[:4]
    cols = ["response"] + list(m.exog_names)
    ax.imshow(E != 0, cmap=plt.matplotlib.colors.ListedColormap(
        [SURFACE, "#2b4a78"]), aspect="auto")
    for (i, j), v in np.ndenumerate(E):
        ax.text(j, i, f"{v + 0.0:g}", ha="center", va="center",
                color=TEXT if v != 0 else TEXT_2, fontsize=9.5)
    ax.set_xticks(range(len(cols)), cols, rotation=35, ha="right",
                  fontsize=9)
    ax.set_yticks(range(4), ["obs 1, row 1", "obs 1, row 2",
                             "obs 2, row 1", "obs 2, row 2"], fontsize=9)
    ax.axhline(1.5, color=TEXT_2, lw=1.2)
    ax.axvline(0.5, color=TEXT_2, lw=1.2)
    ax.grid(False)
    ax.set_title(title, fontsize=11)
    for s in ax.spines.values():
        s.set_visible(False)
fig.suptitle("y in {0, 1, 2}. Two observations: (y = 1, x = 0.5) and (y = 2, x = -1.2)",
             color=TEXT_2, fontsize=10, x=0.01, ha="left", y=1.02)
fig.tight_layout()
save(fig, BUNDLE, "expanded_design.png")

# --- fits ---------------------------------------------------------------
og = OrdinalGEE(df["yord"], X, df["id"],
                cov_struct=sm.cov_struct.GlobalOddsRatio("ordinal")).fit()
om = OrderedModel(df["yord"], X, distr="logit").fit(method="bfgs", disp=False)
print(og.summary())
print("global odds ratio:", round(og.cov_struct.dep_params, 3))
cmp = pd.DataFrame({
    "OrdinalGEE coef": og.params[["x", "time", "trt"]],
    "OrdinalGEE robust se": og.bse[["x", "time", "trt"]],
    "OrderedModel coef": om.params[["x", "time", "trt"]],
    "OrderedModel naive se": om.bse[["x", "time", "trt"]],
}).round(4)
print(cmp.T)

# NominalIndependence (the default) + robust covariance is the recommended
# setup; GlobalOddsRatio("nominal") is deprecated on main (statsmodels #12269).
ng = NominalGEE(df["ynom"], sm.add_constant(X), df["id"]).fit()
print(ng.summary())
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    try:
        NominalGEE(df["ynom"], sm.add_constant(X), df["id"],
                   cov_struct=sm.cov_struct.GlobalOddsRatio("nominal")).fit()
        outcome = "fit"
    except ValueError as e:
        outcome = f"ValueError: {e}"
kinds = pd.Series([type(x.message).__name__ for x in w]).value_counts()
print("GlobalOddsRatio('nominal'):", outcome, kinds.to_dict())

# --- predict: one row per observation, one column per category ----------
new = pd.DataFrame({"x": [0.0, 1.0], "time": [0.0, 3.0], "trt": [0, 1]})
print("OrdinalGEE.predict:\n", og.predict(new).round(4))
print("linear:\n", og.predict(new, which="linear").round(4))
print("NominalGEE.predict:\n", ng.predict(sm.add_constant(new, has_constant="add")).round(4))
print("offset 0.5 shifts every cumulative logit:\n",
      og.predict(new, offset=np.full(2, 0.5)).round(4))

# --- Figure 2: PA category probabilities over time ----------------------
gh_x, gh_w = np.polynomial.hermite_e.hermegauss(60)
gh_w = gh_w / gh_w.sum()
cuts = np.array([-0.5, 1.0, 2.5])
times = np.linspace(0, 3, 31)
eta = 0.35 * times                                 # x = 0, trt = 0
surv = np.stack([(expit(eta[:, None] + SIGMA_U * gh_x - c) * gh_w).sum(1)
                 for c in cuts], 1)                       # P(y > c)
cum = np.column_stack([np.ones_like(times), surv, np.zeros_like(times)])
truth = cum[:, :-1] - cum[:, 1:]
grid = pd.DataFrame({"x": 0.0, "time": times, "trt": 0})
p_gee = np.asarray(og.predict(grid))
p_om = np.asarray(om.predict(grid))

# pointwise 95% bands: delta method with the robust covariance
from statsmodels.tools.numdiff import approx_fprime  # noqa: E402
gfun = lambda prm: np.asarray(og.model.predict(prm, exog=grid)).ravel()
Jg = approx_fprime(og.params.to_numpy(), gfun, centered=True)
se_g = np.sqrt(np.einsum("ij,jk,ik->i", Jg, og.cov_params().to_numpy(), Jg))
se_g = se_g.reshape(p_gee.shape)
inside = np.abs(p_gee - truth) <= 1.96 * se_g
print("truth inside pointwise 95% band:", inside.mean().round(3),
      "max se:", se_g.max().round(3))

fig, axes = plt.subplots(1, 4, figsize=(9.6, 3.0), sharex=True)
for j, ax in enumerate(axes):
    c = LEVEL_COLORS[j]
    ax.fill_between(times, p_gee[:, j] - 1.96 * se_g[:, j],
                    p_gee[:, j] + 1.96 * se_g[:, j], color=c, alpha=0.2, lw=0)
    ax.plot(times, p_gee[:, j], color=c, ls="--")
    ax.plot(times, truth[:, j], color=TEXT, lw=1.4)
    ax.set_title(f"P(y = {j})")
    ax.set_xlabel("time")
axes[0].plot([], [], color=TEXT, lw=1.4, label="PA truth")
axes[0].plot([], [], color=NEUTRAL, ls="--", label="OrdinalGEE, 95% band")
axes[0].legend(loc="upper right", fontsize=8.5)
fig.suptitle("x = 0, trt = 0", color=TEXT_2, fontsize=10, x=0.01, ha="left",
             y=1.03)
fig.tight_layout()
save(fig, BUNDLE, "pa_probs_time.png")
print("max |GEE - OrderedModel| on grid:", np.abs(p_gee - p_om).max().round(4))
print("max |GEE - truth| on grid:", np.abs(p_gee - truth).max().round(4))

# --- Figure 3: what clustering does to the standard errors --------------
fig, ax = plt.subplots(figsize=(6.8, 3.2))
rows = [(v, src) for v in ["x", "time", "trt"]
        for src in ["OrderedModel", "OrdinalGEE"]]
for i, (v, src) in enumerate(rows):
    r = om if src == "OrderedModel" else og
    est, se = r.params[v], r.bse[v]
    c = ORANGE if src == "OrderedModel" else BLUE
    ax.plot([est - 1.96 * se, est + 1.96 * se], [i, i], color=c, lw=2,
            solid_capstyle="round")
    ax.plot(est, i, "o", color=c, markeredgecolor=SURFACE, markeredgewidth=2)
ax.set_yticks(range(len(rows)), [f"{v}: {s}" for v, s in rows])
ax.invert_yaxis()
ax.grid(axis="y", visible=False)
ax.set(xlabel="coefficient, 95% CI",
       title="Clustering widens the cluster-level effect, not the within ones")
save(fig, BUNDLE, "se_compare.png")

# --- negative probabilities when thresholds cross -----------------------
bad = og.params.copy()
bad.iloc[1] = bad.iloc[0] + 0.3                          # theta_2 > theta_1
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    p_bad = og.model.predict(bad, exog=new)
print("crossed thresholds ->", np.round(p_bad, 4).tolist(),
      [str(x.message)[:80] for x in w])

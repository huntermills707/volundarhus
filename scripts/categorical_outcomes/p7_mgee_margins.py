"""Post 7: marginal effects for NominalGEE and (by hand) OrdinalGEE."""

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.genmod.generalized_estimating_equations import (NominalGEE,
                                                                 OrdinalGEE)
from statsmodels.miscmodels.ordinal_model import OrderedModel
from statsmodels.tools.numdiff import approx_fprime

from _common import (AQUA, BLUE, NEUTRAL, ORANGE, SURFACE, TEXT_2, YELLOW,
                     ci_frame, plt, save, sim_clustered)

BUNDLE = "cat_outcomes_multicat_gee_margins"
df = sim_clustered(sigma_u=1.5)
X = df[["x", "time", "trt"]]
Xc = sm.add_constant(X)

# --- NominalGEE vs MNLogit -------------------------------------------------
ng = NominalGEE(df["ynom"], Xc, df["id"]).fit()          # NominalIndependence
me_ng = ng.get_margeff(dummy=True)
print(me_ng.summary())
mnl = sm.MNLogit(df["ynom"], Xc)
fits = {
    "MNLogit, naive": mnl.fit(disp=0),
    "MNLogit, cluster": mnl.fit(disp=0, cov_type="cluster",
                                cov_kwds={"groups": df["id"]}),
}
for k, r in fits.items():
    m = r.get_margeff(dummy=True)
    print(k, "max |effect - NominalGEE|:",
          np.abs(m.margeff - me_ng.margeff).max().round(10),
          "SE ratio to GEE (trt):",
          (m.margeff_se[2] / me_ng.margeff_se[2]).round(3))

# --- Figure 1: per-category effects, three sets of intervals -------------
src = {"MNLogit, naive SE": ci_frame(fits["MNLogit, naive"].get_margeff(dummy=True)),
       "NominalGEE, robust SE": ci_frame(me_ng)}
cats = [0, 1, 2]
fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.3), sharey=True)
for ax, var in zip(axes, ["x", "trt"]):
    for j in cats:
        for k, (name, sf) in enumerate(src.items()):
            row = sf.loc[(j, var)]
            yy = j + (k - 0.5) * 0.3
            c = ORANGE if k == 0 else BLUE
            ax.plot([row.lo, row.hi], [yy, yy], color=c, lw=2,
                    solid_capstyle="round", label=name if j == 0 else None)
            ax.plot(row.effect, yy, "o", color=c, markeredgecolor=SURFACE,
                    markeredgewidth=2)
    ax.axvline(0, color=NEUTRAL, lw=1)
    ax.set_title(f"{var}" + (" (discrete change, cluster-level)"
                             if var == "trt" else " (within-subject)"))
    ax.grid(axis="y", visible=False)
axes[0].set_yticks(cats, [f"P(y = {j})" for j in cats])
axes[0].invert_yaxis()
fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center",
           ncol=2, fontsize=9, bbox_to_anchor=(0.5, -0.1))
fig.supxlabel("average marginal effect, 95% CI", color=TEXT_2, fontsize=10,
              y=0.04)
fig.tight_layout()
save(fig, BUNDLE, "nominal_ame.png")

# --- OrdinalGEE: get_margeff is on the expanded scale -------------------
og = OrdinalGEE(df["yord"], X, df["id"],
                cov_struct=sm.cov_struct.GlobalOddsRatio("ordinal")).fit()
print(og.get_margeff().summary_frame().round(4))

# --- per-category AMEs by hand: delta method on predict -----------------
# This block is printed verbatim in the post.
def per_level_ame(results, X, slopes=(), contrasts=(), h=1e-5):
    """Per-level AMEs and delta-method SEs from any model whose
    predict(params, exog) returns one column per level."""
    X0 = X.to_numpy(float)
    pos = {c: i for i, c in enumerate(X.columns)}

    def probs(params, exog):
        return np.asarray(results.model.predict(params, exog=exog))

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

est, se = per_level_ame(og, X, slopes=["x", "time"], contrasts=["trt"])

K = 4
idx = pd.MultiIndex.from_product([["x", "time", "trt"], range(K)],
                                 names=["var", "level"])
ord_gee = pd.DataFrame({"effect": est, "se": se}, index=idx)
ord_gee["lo"] = ord_gee.effect - 1.96 * ord_gee.se
ord_gee["hi"] = ord_gee.effect + 1.96 * ord_gee.se
print(ord_gee.round(4))
print("sum over levels (must be 0):",
      ord_gee.effect.groupby(level="var").sum().round(12).to_dict())

om = OrderedModel(df["yord"], X, distr="logit").fit(method="bfgs", disp=False)
om_me = ci_frame(om.get_margeff(dummy=True))
print(om_me.round(4))

# the same hand-rolled delta method reproduces OrderedModel.get_margeff
e_om, s_om = per_level_ame(om, X, slopes=["x", "time"], contrasts=["trt"])
me_om = om.get_margeff(dummy=True)
print("by hand vs get_margeff, OrderedModel: max |effect diff|",
      np.abs(e_om - me_om.margeff.ravel()).max(),
      " max |se diff|", np.abs(s_om - me_om.margeff_se.ravel()).max())

# --- Figure 2: OrdinalGEE (robust, by hand) vs OrderedModel (naive) ------
fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.5), sharey=True)
for ax, var in zip(axes, ["x", "trt"]):
    for j in range(K):
        r1 = om_me.loc[(j, var)]
        r2 = ord_gee.loc[(var, j)]
        for k, (r, c, name) in enumerate([
                (r1, ORANGE, "OrderedModel, naive SE"),
                (r2, BLUE, "OrdinalGEE, robust SE (by hand)")]):
            yy = j + (k - 0.5) * 0.3
            ax.plot([r.lo, r.hi], [yy, yy], color=c, lw=2,
                    solid_capstyle="round", label=name if j == 0 else None)
            ax.plot(r.effect, yy, "o", color=c, markeredgecolor=SURFACE,
                    markeredgewidth=2)
    ax.axvline(0, color=NEUTRAL, lw=1)
    ax.set_title(var + (" (discrete change)" if var == "trt" else ""))
    ax.grid(axis="y", visible=False)
axes[0].set_yticks(range(K), [f"P(y = {j})" for j in range(K)])
axes[0].invert_yaxis()
fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center",
           ncol=2, fontsize=9, bbox_to_anchor=(0.5, -0.1))
fig.supxlabel("average marginal effect, 95% CI", color=TEXT_2, fontsize=10,
              y=0.04)
fig.tight_layout()
save(fig, BUNDLE, "ordinal_ame.png")

# --- offsets ------------------------------------------------------------
ng_off = NominalGEE(df["ynom"], Xc, df["id"],
                    offset=np.full(len(df), 0.1)).fit()
try:
    ng_off.get_margeff()
except NotImplementedError as e:
    print("NominalGEE offset ->", e)

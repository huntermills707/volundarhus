"""Post 7: marginal effects for NominalGEE and OrdinalGEE."""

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

# --- OrdinalGEE: per-level effects --------------------------------------
og = OrdinalGEE(df["yord"], X, df["id"],
                cov_struct=sm.cov_struct.GlobalOddsRatio("ordinal")).fit()
me_og = og.get_margeff(dummy=True)
print(me_og.summary())
ord_gee = ci_frame(me_og)
print("sum over levels (must be 0):", me_og.margeff.sum(1).round(12))

om = OrderedModel(df["yord"], X, distr="logit").fit(method="bfgs", disp=False)
om_me = ci_frame(om.get_margeff(dummy=True))
print(om_me.round(4))
print("SE ratio, OrdinalGEE robust / OrderedModel naive (trt):",
      (ord_gee.xs("trt", level="var").se
       / om_me.xs("trt", level="var").se).round(3).tolist())

# under independence, OrdinalGEE is the OrderedModel fit
oi = OrdinalGEE(df["yord"], X, df["id"]).fit()           # OrdinalIndependence
omc = OrderedModel(df["yord"], X, distr="logit").fit(
    method="bfgs", disp=False, gtol=1e-8, maxiter=500,
    cov_type="cluster", cov_kwds={"groups": df["id"]})
me_oi, me_omc = oi.get_margeff(dummy=True), omc.get_margeff(dummy=True)
print("independence: max |effect diff|",
      np.abs(me_oi.margeff - me_omc.margeff).max(),
      " SE ratio range", (me_oi.margeff_se / me_omc.margeff_se).min().round(3),
      (me_oi.margeff_se / me_omc.margeff_se).max().round(3))

# --- offsets: delta method on predict -----------------------------------
# This function is printed verbatim in the post.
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

# without an offset it must reproduce the built-in effects
for name, res, design in [("OrdinalGEE", og, X), ("OrderedModel", om, X),
                          ("NominalGEE", ng, Xc)]:
    e, s = per_level_ame(res, design, slopes=["x", "time"], contrasts=["trt"])
    m = res.get_margeff(dummy=True)
    print(f"by hand vs get_margeff, {name}: max |effect diff|",
          np.abs(e - m.margeff.ravel()).max(),
          " max |se diff|", np.abs(s - m.margeff_se.ravel()).max())

# --- Figure 2: OrdinalGEE (robust) vs OrderedModel (naive) ---------------
K = 4
fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.5), sharey=True)
for ax, var in zip(axes, ["x", "trt"]):
    for j in range(K):
        r1 = om_me.loc[(j, var)]
        r2 = ord_gee.loc[(j, var)]
        for k, (r, c, name) in enumerate([
                (r1, ORANGE, "OrderedModel, naive SE"),
                (r2, BLUE, "OrdinalGEE, robust SE")]):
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
my_offset = np.full(len(df), 0.1)
ng_off = NominalGEE(df["ynom"], Xc, df["id"], offset=my_offset).fit()
og_off = OrdinalGEE(df["yord"], X, df["id"], offset=my_offset).fit()
for name, res, design in [("NominalGEE", ng_off, Xc),
                          ("OrdinalGEE", og_off, X)]:
    try:
        res.get_margeff()
    except NotImplementedError as e:
        print(name, "offset ->", e)
    e, s = per_level_ame(res, design, slopes=["x", "time"],
                         contrasts=["trt"], offset=my_offset)
    print(name, "by hand with offset:", e.round(4)[:4], s.round(4)[:4])

# --- limitations: get_prediction ----------------------------------------
for name, res, new in [("NominalGEE", ng, Xc.iloc[:2]),
                       ("OrdinalGEE", og, X.iloc[:2])]:
    try:
        res.get_prediction(exog=new)
        print(name, "get_prediction works now: update the post")
    except (TypeError, ValueError) as e:
        print(name, "get_prediction ->", type(e).__name__, e)

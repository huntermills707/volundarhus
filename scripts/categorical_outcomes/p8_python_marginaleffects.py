"""Post 8: predictions, comparisons, and slopes with marginaleffects."""

from importlib.metadata import version

import numpy as np
import polars as pl
import statsmodels.formula.api as smf
from marginaleffects import (avg_comparisons, avg_predictions, avg_slopes,
                             datagrid, predictions, slopes)
from statsmodels.miscmodels.ordinal_model import OrderedModel

from _common import (AQUA, BLUE, NEUTRAL, ORANGE, SURFACE, TEXT_2, UCLA_LEVELS,
                     load_anes, load_ucla, plt, save)

BUNDLE = "cat_outcomes_python_marginaleffects"
COLORS = [BLUE, AQUA, ORANGE]
print("marginaleffects", version("marginaleffects"))

# --- Binary logit: parity with get_margeff ---------------------------------
df = load_ucla()
df["applied"] = (df["apply"] != "unlikely").astype(int)
res = smf.logit("applied ~ pared + public + gpa", df).fit(disp=0)

ame = avg_slopes(res)
print("\nBinary logit, avg_slopes:\n", ame)
native = res.get_margeff(at="overall", dummy=True)
native_names = res.model.exog_names[1:]
ame_pd = ame.to_pandas().set_index("term").loc[native_names]
np.testing.assert_allclose(ame_pd["estimate"], native.margeff,
                           rtol=2e-4, atol=1e-7)
np.testing.assert_allclose(ame_pd["std_error"], native.margeff_se,
                           rtol=2e-4, atol=1e-7)
print("max |marginaleffects - get_margeff|, effect / SE:",
      np.abs(ame_pd["estimate"].to_numpy() - native.margeff).max(),
      np.abs(ame_pd["std_error"].to_numpy() - native.margeff_se).max())

pared_comparison = avg_comparisons(res, variables={"pared": [0, 1]})
print("\npared comparison:\n", pared_comparison)
profiles = datagrid(res, gpa=[2.0, 3.0, 4.0], pared=[0, 1], public=0)
print("\nAdjusted predictions at named profiles:\n",
      predictions(res, newdata=profiles).select(
          ["gpa", "pared", "estimate", "std_error", "conf_low", "conf_high"]))

# --- Interactions: formula-aware slopes and subgroup averages --------------
inter = smf.logit("applied ~ pared * gpa + public", df).fit(disp=0)
print("\nInteraction model, overall GPA AME:\n",
      avg_slopes(inter, variables="gpa"))
print("\nInteraction model, GPA AME by pared:\n",
      avg_slopes(inter, variables="gpa", by="pared"))

grid = datagrid(inter, gpa=np.linspace(2.0, 4.0, 100), pared=[0, 1], public=0)
pred = predictions(inter, newdata=grid).to_pandas()
slope = slopes(inter, variables="gpa", newdata=grid).to_pandas()
fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.5))
for value, color in [(0, BLUE), (1, ORANGE)]:
    p = pred[pred["pared"] == value]
    s = slope[slope["pared"] == value]
    for ax, data in zip(axes, [p, s]):
        ax.plot(data["gpa"], data["estimate"], color=color,
                label=f"pared = {value}")
        ax.fill_between(data["gpa"], data["conf_low"], data["conf_high"],
                        color=color, alpha=0.16, linewidth=0)
axes[0].set(xlabel="GPA", ylabel=r"$\hat P(\mathrm{applied})$",
            title="Adjusted predictions", ylim=(0, 1.05))
axes[1].axhline(0, color=NEUTRAL, lw=1)
axes[1].set(xlabel="GPA", ylabel=r"$\partial \hat P / \partial\,\mathrm{GPA}$",
            title="GPA slope, with the interaction")
axes[0].legend(loc="upper left")
fig.suptitle("pared = 0 or 1; public = 0; shaded bands are 95% CIs",
             x=0.02, ha="left", color=TEXT_2, fontsize=9.5)
fig.tight_layout()
save(fig, BUNDLE, "interaction_effects.png")

# HC3 must be selected when fitting a nonlinear statsmodels model.
res_hc3 = smf.logit("applied ~ pared + public + gpa", df).fit(
    disp=0, cov_type="HC3")
print("\nGPA AME with HC3 covariance:\n",
      avg_slopes(res_hc3, variables="gpa"))

# --- MNLogit: one row per category -----------------------------------------
party = load_anes()
party["y"] = party["party"].cat.codes
mnl = smf.mnlogit("y ~ selfLR + age + educ + income", party).fit(disp=0)
mnl_ame = avg_slopes(mnl, variables="selfLR")
party_labels = {"0": "Democrat", "1": "Independent", "2": "Republican"}
print("\nMNLogit, ideology AME by party:\n", mnl_ame.with_columns(
    pl.col("group").replace_strict(party_labels)))

mnl_native = mnl.get_margeff()
row = mnl.model.exog_names.index("selfLR") - 1
np.testing.assert_allclose(mnl_ame["estimate"].to_numpy(),
                           mnl_native.margeff[row], rtol=2e-4, atol=1e-7)
np.testing.assert_allclose(mnl_ame["std_error"].to_numpy(),
                           mnl_native.margeff_se[row], rtol=2e-4, atol=1e-7)
print("MNLogit max |marginaleffects - get_margeff|, effect / SE:",
      np.abs(mnl_ame["estimate"].to_numpy()
             - mnl_native.margeff[row]).max(),
      np.abs(mnl_ame["std_error"].to_numpy()
             - mnl_native.margeff_se[row]).max())

# --- OrderedModel: local slopes and a two-point contrast --------------------
ordered = OrderedModel.from_formula(
    "apply ~ pared + public + gpa", data=df, distr="logit"
).fit(method="bfgs", disp=False)
ordered_ame = avg_slopes(ordered)
level_labels = {str(j): level for j, level in enumerate(UCLA_LEVELS)}
print("\nOrderedModel, AMEs by level:\n", ordered_ame.with_columns(
    pl.col("group").replace_strict(level_labels)))
print("\nOrderedModel, adjusted category distribution:\n",
      avg_predictions(ordered))
ordered_contrast = avg_comparisons(ordered, variables={"gpa": [2, 4]})
print("\nOrderedModel, GPA 4 versus 2:\n", ordered_contrast.with_columns(
    pl.col("group").replace_strict(level_labels)))

ordered_grid = datagrid(ordered, gpa=np.linspace(2.0, 4.0, 100),
                        pared=0, public=0)
ordered_pred = predictions(ordered, newdata=ordered_grid).to_pandas()
fig, ax = plt.subplots(figsize=(7.2, 3.8))
for j, (level, color) in enumerate(zip(UCLA_LEVELS, COLORS)):
    p = ordered_pred[ordered_pred["group"] == str(j)]
    ax.plot(p["gpa"], p["estimate"], color=color, label=level)
    ax.fill_between(p["gpa"], p["conf_low"], p["conf_high"],
                    color=color, alpha=0.16, linewidth=0)
ax.set(xlabel="GPA", ylabel="adjusted probability", ylim=(0, 0.9),
       title="Ordered logit predictions (pared = 0, public = 0)")
ax.legend(loc="center right")
fig.tight_layout()
save(fig, BUNDLE, "ordinal_predictions.png")

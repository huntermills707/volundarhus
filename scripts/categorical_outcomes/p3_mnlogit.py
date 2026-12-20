"""Post 3: nominal outcomes with MNLogit (anes96 party identification)."""

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

from _common import (AQUA, BLUE, NEUTRAL, ORANGE, SURFACE, TEXT_2, label_end,
                     ci_frame, load_anes, plt, save)

BUNDLE = "cat_outcomes_mnlogit"
CATS = ["Democrat", "Independent", "Republican"]
COLORS = dict(zip(CATS, [BLUE, AQUA, ORANGE]))

df = load_anes()
df["y"] = df["party"].cat.codes          # 0 Dem (reference), 1 Ind, 2 Rep
res = smf.mnlogit("y ~ selfLR + age + educ + income", df).fit(disp=0)
print(res.summary())
print(df["party"].value_counts().to_dict())

me = res.get_margeff()
print(me.summary())
sf = ci_frame(me)
print("row sums of margeff (must be 0):", me.margeff.sum(1).round(12))

# --- reference category: coefficients change, probabilities do not -----
df["y_rep_base"] = df["y"].map({2: 0, 0: 1, 1: 2})   # Rep becomes reference
res2 = smf.mnlogit("y_rep_base ~ selfLR + age + educ + income", df).fit(disp=0)
p1 = res.predict()
p2 = np.asarray(res2.predict())[:, [1, 2, 0]]
print("max |dP| after re-basing:", np.abs(np.asarray(p1) - p2).max())
print("coef(selfLR) base Dem:", res.params.loc["selfLR"].round(3).to_dict())
print("coef(selfLR) base Rep:", res2.params.loc["selfLR"].round(3).to_dict())

# --- Figure 1: P(category) along ideology ------------------------------
grid = pd.DataFrame({"selfLR": np.linspace(1, 7, 121),
                     "age": df.age.mean(), "educ": df.educ.mean(),
                     "income": df.income.mean()})
pg = np.asarray(res.predict(grid))
fig, ax = plt.subplots(figsize=(6.8, 3.9))
for j, cat in enumerate(CATS):
    ax.plot(grid.selfLR, pg[:, j], color=COLORS[cat])
    end = 0 if cat == "Democrat" else -1
    label_end(ax, grid.selfLR.iloc[end], pg[end, j], cat,
              dx=-70 if cat == "Democrat" else 4)
b_ind = res.params.loc["selfLR"].iloc[0]
jmax = pg[:, 1].argmax()
ax.annotate(rf"$\hat\beta_{{\mathrm{{Ind}},\,\mathrm{{selfLR}}}} = {b_ind:.2f} > 0$,"
            "\nyet P(Independent) peaks and falls",
            (grid.selfLR[jmax], pg[jmax, 1]), xytext=(0, 125),
            textcoords="offset points", ha="center", color=TEXT_2, fontsize=9.5,
            arrowprops=dict(arrowstyle="-", color=NEUTRAL))
ax.set_xlim(0.6, 8.2)
ax.set_ylim(-0.03, 1.05)
ax.set(xlabel="self-placement, liberal (1) to conservative (7)",
       ylabel="predicted probability",
       title="Party ID along ideology, other covariates at their means")
save(fig, BUNDLE, "probs_selflr.png")

# --- Figure 2: AMEs per category, with 95% CIs -------------------------
fig, axes = plt.subplots(1, 3, figsize=(9.0, 3.2), sharey=True)
vars_ = ["selfLR", "educ", "income"]
for ax, var in zip(axes, vars_):
    for j, cat in enumerate(CATS):
        row = sf.loc[(j, var)]
        ax.plot([row["lo"], row["hi"]], [j, j],
                color=COLORS[cat], lw=2, solid_capstyle="round")
        ax.plot(row["effect"], j, "o", color=COLORS[cat],
                markeredgecolor=SURFACE, markeredgewidth=2)
    ax.axvline(0, color=NEUTRAL, lw=1)
    ax.set_title(var)
    ax.grid(axis="y", visible=False)
axes[0].set_yticks(range(3), CATS)
axes[0].invert_yaxis()
fig.supxlabel("average marginal effect on P(category), 95% CI",
              color=TEXT_2, fontsize=10)
fig.tight_layout()
save(fig, BUNDLE, "ame_by_category.png")

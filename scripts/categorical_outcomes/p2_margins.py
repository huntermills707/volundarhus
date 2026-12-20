"""Post 2: marginal effects for a GLM, by hand and with get_margeff."""

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

from _common import (AQUA, BLUE, NEUTRAL, ORANGE, SURFACE, TEXT_2, load_ucla,
                     plt, save)

BUNDLE = "cat_outcomes_margins"

df = load_ucla()
df["applied"] = (df["apply"] != "unlikely").astype(int)
res = smf.logit("applied ~ pared + public + gpa", df).fit(disp=0)
b = res.params

# --- the three flavours of dP/dgpa --------------------------------------
X = res.model.exog
p = res.predict()
ind_me = p * (1 - p) * b["gpa"]              # one slope per student
ame = ind_me.mean()
xbar = X.mean(0)
pbar = 1 / (1 + np.exp(-xbar @ b.values))
mem = pbar * (1 - pbar) * b["gpa"]
print(f"AME by hand {ame:.5f}  MEM by hand {mem:.5f}")
for at in ["overall", "mean"]:
    print(res.get_margeff(at=at).summary_frame().round(4))
print(res.get_margeff(at="overall", dummy=True).summary_frame().round(4))

# --- delta method by hand: AME of gpa -----------------------------------
# AME(b) = mean_i f(x_i'b) b_gpa,  f = logistic density
# d AME / d b_k = mean_i [ f'(x_i'b) x_ik b_gpa + f(x_i'b) 1{k = gpa} ]
f = p * (1 - p)
fprime = f * (1 - 2 * p)
k = list(b.index).index("gpa")
J = (fprime[:, None] * X * b["gpa"]).mean(0)
J[k] += f.mean()
se = np.sqrt(J @ res.cov_params().values @ J)
print(f"delta-method SE by hand {se:.5f}  vs get_margeff "
      f"{res.get_margeff().margeff_se[k - 1]:.5f}")

# --- Figure 1: the slope is a function, not a number --------------------
grid = np.linspace(1.9, 4.0, 200)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.6, 3.7), sharex=True)
for pared, c in [(0, BLUE), (1, ORANGE)]:
    pg = res.predict(pd.DataFrame({"gpa": grid, "pared": pared, "public": 0}))
    ax1.plot(grid, pg, color=c, label=f"pared = {pared}")
    ax2.plot(grid, pg * (1 - pg) * b["gpa"], color=c, label=f"pared = {pared}")
ax2.axhline(ame, color=AQUA, lw=1.5, ls="--")
ax2.annotate(f"AME = {ame:.3f}", (2.0, ame), xytext=(0, -14),
             textcoords="offset points", color=TEXT_2, fontsize=9.5)
ax1.plot(df.gpa, np.full(len(df), ax1.get_ylim()[0]), "|", color=NEUTRAL,
         ms=8, alpha=0.6)
ax1.legend(loc="upper left")
ax1.set(xlabel="GPA", ylabel=r"$\hat P(\mathrm{applied})$",
        title="Adjusted predictions (public = 0)")
ax2.set(xlabel="GPA", ylabel=r"$\partial \hat P / \partial\,\mathrm{gpa}$",
        title="Marginal effect at each profile")
fig.tight_layout()
save(fig, BUNDLE, "slopes_on_curve.png")

# --- Figure 2: distribution of individual effects -----------------------
fig, ax = plt.subplots(figsize=(6.8, 3.4))
ax.hist(ind_me, bins=30, color=BLUE, edgecolor=SURFACE, linewidth=1.5)
for v, name, c in [(ame, "AME", ORANGE), (mem, "MEM", AQUA)]:
    ax.axvline(v, color=c, lw=2)
    ax.annotate(f"{name} = {v:.4f}", (v, ax.get_ylim()[1] * 0.92),
                xytext=(-80, 0),
                textcoords="offset points", color=TEXT_2, fontsize=9.5)
ax.grid(axis="x", visible=False)
ax.set(xlabel=r"$\partial \hat P_i / \partial\,\mathrm{gpa}$",
       ylabel="students", title="400 individual slopes, two summaries")
save(fig, BUNDLE, "individual_effects.png")

# --- exposure: rate scale vs count scale --------------------------------
rng = np.random.default_rng(7)
n = 1500
x = rng.normal(size=n)
t = rng.uniform(0.5, 4.0, size=n)
y = rng.poisson(t * np.exp(-0.5 + 0.4 * x))
pois = sm.GLM(y, sm.add_constant(x), family=sm.families.Poisson(),
              exposure=t).fit()
bp = pois.params
rate_ame = np.mean(np.exp(pois.model.exog @ bp)) * bp[1]
count_ame = np.mean(t * np.exp(pois.model.exog @ bp)) * bp[1]
print(f"get_margeff {pois.get_margeff().margeff[0]:.4f}  "
      f"rate-scale AME {rate_ame:.4f}  count-scale AME {count_ame:.4f}")
try:
    sm.GLM(y, sm.add_constant(x), family=sm.families.Poisson(),
           offset=np.log(t)).fit().get_margeff()
except NotImplementedError as e:
    print("offset ->", e)

tt = np.linspace(0.5, 4.0, 50)
fig, ax = plt.subplots(figsize=(6.8, 3.4))
ax.plot(tt, rate_ame * tt, color=BLUE)
ax.axhline(pois.get_margeff().margeff[0], color=ORANGE, lw=2)
ax.axvline(1.0, color=NEUTRAL, ls=":", lw=1)
ax.annotate("AME on expected count at exposure t", (3.2, rate_ame * 3.2),
            xytext=(-200, 10), textcoords="offset points", color=TEXT_2,
            fontsize=9.5)
ax.annotate("get_margeff(): the rate, i.e. t = 1", (2.4,
            pois.get_margeff().margeff[0]), xytext=(0, -16),
            textcoords="offset points", color=TEXT_2, fontsize=9.5)
ax.set(xlabel="exposure t", ylabel=r"$\partial E[y]/\partial x$ (averaged)",
       title="With exposure, the effect has to name its scale")
save(fig, BUNDLE, "exposure_scale.png")

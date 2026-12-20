"""Post 1: GLMs, link functions, offsets and exposures."""

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

from _common import (AQUA, BLUE, NEUTRAL, ORANGE, TEXT_2, label_end,
                     load_ucla, plt, save)

BUNDLE = "cat_outcomes_glm"

# --- Figure 1: inverse links -------------------------------------------
eta = np.linspace(-5, 5, 400)
links = {
    "logit": 1 / (1 + np.exp(-eta)),
    "probit": stats.norm.cdf(eta),
    "cloglog": 1 - np.exp(-np.exp(eta)),
}
fig, ax = plt.subplots(figsize=(6.8, 3.8))
for (name, p), c in zip(links.items(), [BLUE, ORANGE, AQUA]):
    ax.plot(eta, p, color=c, label=name)
ax.legend(loc="upper left")
ax.axhline(0.5, color=NEUTRAL, lw=0.8, ls=":")
ax.set(xlabel=r"linear predictor $\eta$", ylabel=r"$\mu = g^{-1}(\eta)$",
       title="Inverse links for a binary mean")
ax.annotate("cloglog reaches 1 faster than it leaves 0:\n"
            r"$g^{-1}(0) = 1 - e^{-1} \approx 0.632$",
            (0, 1 - np.exp(-1)), xytext=(0.8, 0.22), color=TEXT_2,
            fontsize=9.5, arrowprops=dict(arrowstyle="-", color=NEUTRAL))
save(fig, BUNDLE, "inverse_links.png")

# --- UCLA binary: three links, same data --------------------------------
df = load_ucla()
df["applied"] = (df["apply"] != "unlikely").astype(int)
fits = {
    name: smf.glm("applied ~ pared + public + gpa", df,
                  family=sm.families.Binomial(link)).fit()
    for name, link in [("logit", sm.families.links.Logit()),
                       ("probit", sm.families.links.Probit()),
                       ("cloglog", sm.families.links.CLogLog())]
}
print(fits["logit"].summary())
print(pd.DataFrame({k: v.params for k, v in fits.items()}).round(3))
print("AIC", {k: round(v.aic, 2) for k, v in fits.items()})
print("logit params / probit params",
      (fits["logit"].params / fits["probit"].params).round(2).to_dict())

grid = pd.DataFrame({"gpa": np.linspace(1.9, 4.0, 100), "pared": 0, "public": 0})
fig, ax = plt.subplots(figsize=(6.8, 3.8))
for (name, r), c in zip(fits.items(), [BLUE, ORANGE, AQUA]):
    ax.plot(grid.gpa, r.predict(grid), color=c, label=name)
ax.set(xlabel="GPA", ylabel=r"$\hat P(\mathrm{apply} \geq \mathrm{somewhat})$",
       title="Three links, one dataset (pared = 0, public = 0)")
ax.legend(loc="upper left")
save(fig, BUNDLE, "ucla_links.png")

# --- Offsets and exposure: a rate model ---------------------------------
rng = np.random.default_rng(2026)
n = 2000
x = rng.normal(size=n)
# follow-up time is longer for high-x units: exposure confounds x
t = np.exp(0.6 * x + rng.normal(scale=0.5, size=n))
mu = t * np.exp(-1.0 + 0.3 * x)
y = rng.poisson(mu)
sim = pd.DataFrame(dict(y=y, x=x, t=t, logt=np.log(t)))

specs = {
    "exposure=t": smf.glm("y ~ x", sim, family=sm.families.Poisson(),
                          exposure=sim["t"]).fit(),
    "log t as covariate": smf.glm("y ~ x + logt", sim,
                                  family=sm.families.Poisson()).fit(),
    "exposure ignored": smf.glm("y ~ x", sim,
                                family=sm.families.Poisson()).fit(),
}
for k, r in specs.items():
    print(k, r.params.round(3).to_dict(), "AIC", round(r.aic, 1))
free = specs["log t as covariate"]
print("Wald H0: coef(logt) = 1 ->", free.t_test("logt = 1"))

fig, ax = plt.subplots(figsize=(6.8, 2.9))
for i, (k, r) in enumerate(specs.items()):
    lo, hi = r.conf_int().loc["x"]
    c = [BLUE, AQUA, ORANGE][i]
    ax.plot([lo, hi], [i, i], color=c, lw=2, solid_capstyle="round")
    ax.plot(r.params["x"], i, "o", color=c, ms=8,
            markeredgecolor="#1e2d47", markeredgewidth=2)
ax.axvline(0.3, color=NEUTRAL, ls="--", lw=1)
ax.text(0.3, 2.45, r" true $\beta_x = 0.3$", color=TEXT_2, fontsize=9.5)
ax.set_yticks(range(3), list(specs))
ax.set_ylim(-0.5, 2.7)
ax.invert_yaxis()
ax.grid(axis="y", visible=False)
ax.set(xlabel=r"$\hat\beta_x$ with 95% CI",
       title="Exposure correlated with x biases the naive fit")
save(fig, BUNDLE, "offset_bias.png")

# --- cloglog + log(t) offset recovers a Poisson-process rate -------------
lam = np.exp(-1.0 + 0.3 * x)
event = (rng.uniform(size=n) < 1 - np.exp(-lam * t)).astype(int)
cl = sm.GLM(event, sm.add_constant(x),
            family=sm.families.Binomial(sm.families.links.CLogLog()),
            offset=np.log(t)).fit()
lg = sm.GLM(event, sm.add_constant(x), family=sm.families.Binomial(),
            offset=np.log(t)).fit()
print("cloglog + offset:", cl.params.round(3), "(truth -1.0, 0.3)")
print("logit + offset (misspecified):", lg.params.round(3),
      "AIC", round(cl.aic, 1), round(lg.aic, 1))

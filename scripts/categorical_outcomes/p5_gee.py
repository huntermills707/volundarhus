"""Post 5: GEE, population-averaged effects, sandwich SEs, exposure."""

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy.special import expit

from _common import (AQUA, BLUE, NEUTRAL, ORANGE, SURFACE, TEXT_2, YELLOW,
                     ci_frame, label_end, plt, save, sim_clustered)

BUNDLE = "cat_outcomes_gee"
SIGMA_U = 1.5

df = sim_clustered(sigma_u=SIGMA_U)
fam = sm.families.Binomial()
fits = {
    name: smf.gee("ybin ~ x + time + trt", "id", df, family=fam,
                  cov_struct=cs).fit()
    for name, cs in [("independence", sm.cov_struct.Independence()),
                     ("exchangeable", sm.cov_struct.Exchangeable())]
}
glm = smf.glm("ybin ~ x + time + trt", df, family=fam).fit()
print(fits["exchangeable"].summary())
print("working correlation (exch):",
      round(fits["exchangeable"].cov_struct.dep_params, 3))
tab = pd.DataFrame({
    "GLM coef": glm.params, "GLM se": glm.bse,
    **{f"GEE-{k} coef": r.params for k, r in fits.items()},
    **{f"GEE-{k} se": r.bse for k, r in fits.items()},
}).round(3)
print(tab.T)

c2 = (16 * np.sqrt(3) / (15 * np.pi)) ** 2
atten = 1 / np.sqrt(1 + c2 * SIGMA_U**2)
print(f"Zeger approx: PA x ~ {0.8 * atten:.3f} (SS 0.8), "
      f"time {0.35 * atten:.3f} (SS 0.35), trt {0.6 * atten:.3f} (SS 0.6)")

me = fits["exchangeable"].get_margeff()
print(me.summary())

# --- Figure 1: subject-specific vs population-averaged -------------------
gh_x, gh_w = np.polynomial.hermite_e.hermegauss(60)
gh_w = gh_w / gh_w.sum()
xs = np.linspace(-3, 3, 200)
eta_ss = 0.8 * xs - 1.0                                   # time = 0
pa_true = (expit(eta_ss[:, None] + SIGMA_U * gh_x[None, :]) * gh_w).sum(1)
gee_hat = fits["exchangeable"].predict(pd.DataFrame({"x": xs, "time": 0.0, "trt": 0}))

fig, ax = plt.subplots(figsize=(6.8, 3.9))
for q in np.linspace(-2, 2, 9) * SIGMA_U:
    ax.plot(xs, expit(eta_ss + q), color=NEUTRAL, lw=0.9, alpha=0.55)
ax.plot(xs, expit(eta_ss), color=ORANGE)
ax.plot(xs, pa_true, color=BLUE)
ax.plot(xs, gee_hat, color=AQUA, ls="--")
label_end(ax, 3, expit(eta_ss[-1]), r"subject with $u_i = 0$")
label_end(ax, 3, pa_true[-1] - 0.035, "population average (truth)")
label_end(ax, 3, gee_hat.iloc[-1] - 0.10 if hasattr(gee_hat, "iloc")
          else gee_hat[-1] - 0.10, "GEE fit")
ax.annotate(r"grey: subjects at $u_i = \pm 0.5, \ldots, \pm 2\,\sigma_u$",
            (-2.9, 0.93), color=TEXT_2, fontsize=9.5)
ax.set_xlim(-3, 3)
ax.set(xlabel="x (time = 0, trt = 0)", ylabel="P(y = 1)",
       title="Averaging logistic curves flattens them")
save(fig, BUNDLE, "pa_vs_ss.png")

# --- Figure 2: small-sample coverage of sandwich SEs --------------------
# Poisson with a random intercept: the marginal mean is exactly
# exp(b0 + s^2/2 + b1 x), so the PA slope equals the SS slope (0.4).
def one_rep(n_groups, rng, n_time=4):
    g = np.repeat(np.arange(n_groups), n_time)
    xg = np.repeat(rng.normal(size=n_groups), n_time)     # cluster-level part
    x = xg + 0.5 * rng.normal(size=g.size)
    u = np.repeat(rng.normal(scale=0.7, size=n_groups), n_time)
    expo = rng.uniform(0.5, 2.0, size=g.size)
    y = rng.poisson(expo * np.exp(-0.3 + 0.4 * x + u))
    X = sm.add_constant(x)
    out = {}
    fam = sm.families.Poisson()
    naive = sm.GLM(y, X, family=fam, exposure=expo).fit()
    out["GLM model-based"] = naive.conf_int()[1]
    for cov in ["robust", "bias_reduced"]:
        r = sm.GEE(y, X, groups=g, family=fam, exposure=expo,
                   cov_struct=sm.cov_struct.Exchangeable()).fit(cov_type=cov)
        lo, hi = r.conf_int()[1]
        out[f"GEE {cov.replace('_', '-')}"] = (lo, hi)
    return {k: lo <= 0.4 <= hi for k, (lo, hi) in out.items()}


rng = np.random.default_rng(12)
G = [10, 20, 40, 80, 160, 320, 640]
reps = 400
cov = {}
for n_groups in G:
    hits = [one_rep(n_groups, rng) for _ in range(reps)]
    cov[n_groups] = pd.DataFrame(hits).mean()
cov = pd.DataFrame(cov).T
print(cov.round(3))

fig, ax = plt.subplots(figsize=(6.8, 3.6))
mc = 1.96 * np.sqrt(0.95 * 0.05 / reps)
ax.axhspan(0.95 - mc, 0.95 + mc, color=NEUTRAL, alpha=0.18, lw=0)
ax.axhline(0.95, color=NEUTRAL, lw=1)
for col, c in zip(cov.columns, [ORANGE, BLUE, AQUA]):
    ax.plot(G, cov[col], "o-", color=c, markeredgecolor=SURFACE,
            markeredgewidth=2, label=col)
ax.set_xscale("log")
ax.set_xticks(G, [str(g) for g in G])
ax.minorticks_off()
ax.set_ylim(0.5, 1.0)
ax.legend(loc="lower left")
ax.set(xlabel="number of clusters (4 obs each)",
       ylabel="coverage of nominal 95% CI",
       title=f"Sandwich SEs need many clusters when frailty is skewed ({reps} reps/pt)")
save(fig, BUNDLE, "coverage.png")

# --- exposure in a Poisson GEE ------------------------------------------
pois = smf.gee("count ~ x + time + trt", "id", df, family=sm.families.Poisson(),
               cov_struct=sm.cov_struct.Exchangeable(),
               exposure=df["expo"]).fit()
print(pois.params.round(3).to_dict(), "(truth x 0.4, time 0.1, trt 0.3)")
bp = pois.params.values
X = pois.model.exog
print("get_margeff:", pois.get_margeff().margeff.round(4),
      " rate-scale AME:", (np.exp(X @ bp).mean() * bp[1:]).round(4),
      " count-scale AME:", ((df.expo * np.exp(X @ bp)).mean() * bp[1:]).round(4))

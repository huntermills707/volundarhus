"""Post 4: ordinal outcomes with OrderedModel and its get_margeff."""

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.miscmodels.ordinal_model import OrderedModel

from _common import (AQUA, BLUE, NEUTRAL, ORANGE, SURFACE, TEXT_2, UCLA_LEVELS,
                     ci_frame, load_ucla, plt, save)

BUNDLE = "cat_outcomes_ordered"
COLORS = [BLUE, AQUA, ORANGE]

df = load_ucla()
mod = OrderedModel(df["apply"], df[["pared", "public", "gpa"]], distr="logit")
res = mod.fit(method="bfgs", disp=False)
print(res.summary())
cuts = mod.transform_threshold_params(res.params)[1:-1]
print("thresholds t_1, t_2:", cuts.round(4))

me = res.get_margeff()
print(me.summary())
print("row sums (must be 0):", me.margeff.sum(1).round(12))
me_dummy = res.get_margeff(dummy=True)
print(ci_frame(me_dummy).round(4))

# --- by-hand check of the analytic derivative --------------------------
b = res.params[["pared", "public", "gpa"]].values
xb = df[["pared", "public", "gpa"]].values @ b
F, f = stats.logistic.cdf, stats.logistic.pdf
t = np.r_[-np.inf, cuts, np.inf]
dP = np.column_stack([f(t[j] - xb) - f(t[j + 1] - xb) for j in range(3)])
ame_gpa = dP.mean(0) * b[2]
print("AME gpa by hand:", ame_gpa.round(6), " get_margeff:",
      me.margeff[2].round(6))

# --- Figure 1: latent variable and thresholds --------------------------
z = np.linspace(-4, 8, 600)
fig, ax = plt.subplots(figsize=(7.2, 3.6))
for xb0, ls, lab in [(2.0 * b[2], "-", "GPA 2.0"), (4.0 * b[2], "--", "GPA 4.0")]:
    dens = stats.logistic.pdf(z - xb0)
    ax.plot(z, dens, color=NEUTRAL if ls == "--" else BLUE, ls=ls, lw=2)
    if ls == "-":
        for j in range(3):
            m = (z > t[j]) & (z <= t[j + 1])
            ax.fill_between(z[m], 0, dens[m], color=COLORS[j], alpha=0.35,
                            lw=0)
    ax.annotate(lab, (xb0, stats.logistic.pdf(0)),
                xytext=(-14 if ls == "-" else 14, 6),
                textcoords="offset points",
                ha="right" if ls == "-" else "left", color=TEXT_2,
                fontsize=9.5)
for j, c in enumerate(cuts):
    ax.axvline(c, color=NEUTRAL, lw=1)
    ax.annotate(rf"$t_{j + 1}$", (c, 0), xytext=(3, 4), textcoords="offset points",
                color=TEXT_2)
for j, name in enumerate(UCLA_LEVELS):
    lo, hi = max(t[j], -4), min(t[j + 1], 8)
    ax.text((lo + hi) / 2 + (0.5 if j == 2 else 0), 0.285, name, ha="center",
            color=TEXT_2, fontsize=9.5)
ax.set_ylim(0, 0.31)
ax.set(xlabel=r"latent $y^* = x'\beta + \varepsilon$", ylabel="density",
       title="Raising GPA slides the latent density across fixed cutpoints")
save(fig, BUNDLE, "latent_thresholds.png")

# --- Figure 2: dP_j / d eta for logit vs cloglog ------------------------
def gumbel_pdf(u):
    """Density of the cloglog link, 0 at +/- infinity."""
    u = np.asarray(u, float)
    out = np.zeros_like(u)
    ok = np.isfinite(u)
    out[ok] = np.exp(u[ok] - np.exp(u[ok]))
    return out


class CLogLog(stats.rv_continuous):
    """Extreme-value (cloglog) error, F(u) = 1 - exp(-exp(u)).

    OrderedModel only knows the strings "logit" and "probit"; anything else
    must be a scipy distribution. The pdf is needed by get_margeff.
    """

    def _cdf(self, x):
        return -np.expm1(-np.exp(x))

    def _pdf(self, x):
        return np.exp(x - np.exp(x))

    def _ppf(self, q):
        return np.log(-np.log1p(-q))


res_cl = OrderedModel(df["apply"], df[["pared", "public", "gpa"]],
                      distr=CLogLog(name="cloglog")).fit(method="bfgs", disp=False)
cuts_cl = res_cl.model.transform_threshold_params(res_cl.params)[1:-1]
print("AIC logit / cloglog:", round(res.aic, 2), round(res_cl.aic, 2))
print("cloglog AME gpa:", res_cl.get_margeff().margeff[2].round(4))

eta = np.linspace(-4, 7, 500)
fig, axes = plt.subplots(1, 2, figsize=(8.8, 3.6), sharey=True)
for ax, (name, dens, cc) in zip(axes, [("logit", stats.logistic.pdf, cuts),
                                        ("cloglog", gumbel_pdf, cuts_cl)]):
    tt = np.r_[-np.inf, cc, np.inf]
    d_mid = None
    for j in range(3):
        d = np.zeros_like(eta)
        if np.isfinite(tt[j]):
            d += dens(tt[j] - eta)
        if np.isfinite(tt[j + 1]):
            d -= dens(tt[j + 1] - eta)
        ax.plot(eta, d, color=COLORS[j], label=UCLA_LEVELS[j])
        if j == 1:
            d_mid = d
    root = eta[np.argmax((d_mid[:-1] > 0) & (d_mid[1:] <= 0))]
    ax.axhline(0, color=NEUTRAL, lw=1)
    ax.plot(root, 0, "o", color=AQUA, markeredgecolor=SURFACE,
            markeredgewidth=2)
    ax.annotate(rf"sign flip at $\eta \approx {root:.2f}$"
                + (rf" $= (t_1+t_2)/2$" if name == "logit" else
                   rf"$\neq (t_1+t_2)/2 = {cc.mean():.2f}$"),
                (root, 0), xytext=(-3.8, 0.33 if name == "logit" else 0.33),
                textcoords="data", color=TEXT_2, fontsize=9,
                arrowprops=dict(arrowstyle="-", color=NEUTRAL))
    ax.set_title(f"{name} link (fitted thresholds)")
    ax.set_xlabel(r"index $\eta = x'\beta$")
axes[0].set_ylabel(r"$\partial P_j / \partial \eta$")
axes[0].legend(loc="lower left", fontsize=9)
fig.tight_layout()
save(fig, BUNDLE, "deriv_by_level.png")

# --- Figure 3: AME per level with CIs -----------------------------------
sf = ci_frame(me_dummy)
vars_ = ["pared", "public", "gpa"]
fig, axes = plt.subplots(1, 3, figsize=(9.0, 3.0), sharey=True)
for ax, var in zip(axes, vars_):
    for j in range(3):
        row = sf.loc[(j, var)]
        ax.plot([row.lo, row.hi], [j, j], color=COLORS[j], lw=2,
                solid_capstyle="round")
        ax.plot(row.effect, j, "o", color=COLORS[j], markeredgecolor=SURFACE,
                markeredgewidth=2)
    ax.axvline(0, color=NEUTRAL, lw=1)
    ax.set_title(var + (" (discrete change)" if var != "gpa" else ""))
    ax.grid(axis="y", visible=False)
axes[0].set_yticks(range(3), UCLA_LEVELS)
axes[0].invert_yaxis()
fig.supxlabel("average marginal effect on P(level), 95% CI", color=TEXT_2,
              fontsize=10)
fig.tight_layout()
save(fig, BUNDLE, "ame_by_level.png")

# --- Figure 4: proportional odds check ----------------------------------
# One binary logit per cumulative split; under proportional odds the slopes
# agree with the ordered model's single beta.
X = sm.add_constant(df[["pared", "public", "gpa"]])
codes = df["apply"].cat.codes
splits = {f"y > {UCLA_LEVELS[k]}": sm.Logit((codes > k).astype(int), X).fit(disp=0)
          for k in range(2)}
fig, axes = plt.subplots(1, 3, figsize=(9.0, 2.6), sharey=True)
ci_o = res.conf_int()
for ax, var in zip(axes, vars_):
    rows = [("ordered logit", res.params[var], *ci_o.loc[var], NEUTRAL)]
    for (k, r), c in zip(splits.items(), [BLUE, ORANGE]):
        rows.append((k, r.params[var], *r.conf_int().loc[var], c))
    for i, (lab, est, lo, hi, c) in enumerate(rows):
        ax.plot([lo, hi], [i, i], color=c, lw=2, solid_capstyle="round")
        ax.plot(est, i, "o", color=c, markeredgecolor=SURFACE,
                markeredgewidth=2)
    ax.axvline(0, color=NEUTRAL, lw=0.8, ls=":")
    ax.set_title(var)
    ax.grid(axis="y", visible=False)
axes[0].set_yticks(range(3), [r[0] for r in rows])
axes[0].invert_yaxis()
fig.supxlabel("coefficient (log-odds), 95% CI", color=TEXT_2, fontsize=10)
fig.tight_layout()
save(fig, BUNDLE, "prop_odds_check.png")
for k, r in splits.items():
    print(k, r.params.round(3).to_dict())

# --- Offset: allowed in the fit, refused by get_margeff -----------------
off = np.where(df["public"] == 1, 0.25, 0.0)
r_off = OrderedModel(df["apply"], df[["pared", "gpa"]], distr="logit",
                     offset=off).fit(method="bfgs", disp=False)
try:
    r_off.get_margeff()
except NotImplementedError as e:
    print("offset ->", e)

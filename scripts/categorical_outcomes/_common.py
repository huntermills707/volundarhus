"""Shared style, data and output helpers for the "Categorical Outcomes in
statsmodels" series.

Every figure is a static PNG drawn on the site's navy surface so it sits
flush in the dark theme. Categorical colors are the first four dark-mode
slots of the reference palette, validated against #1e2d47 (all adjacent
pairs pass CVD and normal-vision separation, all >= 3:1 contrast).
"""

from __future__ import annotations

import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
POSTS = REPO / "content" / "posts"

SURFACE = "#1e2d47"
TEXT = "#efefef"
TEXT_2 = "#9c9c9c"
GRID = "#33445f"
BLUE, ORANGE, AQUA, YELLOW = "#338ced", "#e76624", "#00a888", "#d28e05"
SERIES = [BLUE, ORANGE, AQUA, YELLOW]
NEUTRAL = "#7f8ba0"

plt.rcParams.update(
    {
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "axes.edgecolor": GRID,
        "axes.labelcolor": TEXT,
        "axes.titlecolor": TEXT,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.labelsize": 11,
        "axes.grid": True,
        "axes.axisbelow": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.prop_cycle": matplotlib.cycler(color=SERIES),
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "xtick.color": TEXT_2,
        "ytick.color": TEXT_2,
        "xtick.labelcolor": TEXT_2,
        "ytick.labelcolor": TEXT_2,
        "text.color": TEXT,
        "legend.frameon": False,
        "legend.labelcolor": TEXT,
        "lines.linewidth": 2.0,
        "lines.markersize": 7,
        "font.size": 10.5,
        "figure.dpi": 110,
        "savefig.dpi": 160,
        "savefig.bbox": "tight",
    }
)


def save(fig, bundle: str, name: str) -> Path:
    """Write a figure into a post's page bundle and close it."""
    out = POSTS / bundle / name
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    plt.close(fig)
    print(f"wrote {out.relative_to(REPO)}")
    return out


def label_end(ax, x, y, text, color=TEXT, dx=4, **kw):
    """Direct label at the end of a line (text stays in a text ink)."""
    ax.annotate(
        text,
        (x, y),
        xytext=(dx, 0),
        textcoords="offset points",
        va="center",
        color=color,
        fontsize=10,
        **kw,
    )


# ---------------------------------------------------------------- data ---

UCLA_LEVELS = ["unlikely", "somewhat likely", "very likely"]


def load_ucla() -> pd.DataFrame:
    """UCLA graduate-school application data (n = 400).

    The posts read it from the UCLA OARC site
    (``pd.read_stata("https://stats.oarc.ucla.edu/stat/data/ologit.dta")``);
    statsmodels ships the identical file with its test suite, which is
    used here so the scripts run offline.
    """
    path = (
        Path(statsmodels.__file__).parent
        / "miscmodels/tests/results/ologit_ucla.csv"
    )
    df = pd.read_csv(path)
    df["apply"] = pd.Categorical(df["apply"], categories=UCLA_LEVELS, ordered=True)
    return df


def load_anes() -> pd.DataFrame:
    """anes96 with party ID collapsed to Democrat / Independent / Republican."""
    import statsmodels.api as sm

    df = sm.datasets.anes96.load_pandas().data.copy()
    # PID: 0 strong Dem ... 6 strong Rep; 2-4 lean / pure independents.
    df["party"] = pd.cut(
        df["PID"], [-1, 1, 4, 6], labels=["Democrat", "Independent", "Republican"]
    )
    return df


def sim_clustered(
    n_groups: int = 250,
    n_time: int = 4,
    sigma_u: float = 1.5,
    seed: int = 64,
) -> pd.DataFrame:
    """Longitudinal data with a subject-level random intercept.

    ``trt`` is a cluster-level arm (half the subjects), ``x`` varies within
    subjects. Latent index ``eta = 0.8 x + 0.35 t + 0.6 trt + u_i`` with
    ``u_i ~ N(0, sigma_u^2)`` drives the outcomes:

    * ``ybin``  binary, logistic noise, threshold 1
    * ``yord``  four ordered levels, logistic noise, cuts (-0.5, 1, 2.5)
    * ``ynom``  three nominal choices from a random-intercept multinomial
      logit (the intercept enters choice 1 vs 0 only, choice 2 has its
      own slopes)
    * ``count`` Poisson count over a random follow-up ``expo`` (rate model)

    The default seed is the most typical of seeds 1-200: across the 15
    slope estimates of the independence models for all four outcomes
    (Logit, OrderedModel, MNLogit, Poisson), its largest deviation from the
    simulation mean is 0.86 SD. The single-dataset figures therefore show a
    typical draw; sampling variability is shown by the coverage simulation.
    """
    rng = np.random.default_rng(seed)
    n = n_groups * n_time
    g = np.repeat(np.arange(n_groups), n_time)
    t = np.tile(np.arange(n_time), n_groups).astype(float)
    x = rng.normal(size=n)
    u = np.repeat(rng.normal(scale=sigma_u, size=n_groups), n_time)
    trt = np.repeat(rng.permutation(np.arange(n_groups) % 2), n_time)
    eta = 0.8 * x + 0.35 * t + 0.6 * trt + u
    ybin = (eta + rng.logistic(size=n) > 1.0).astype(int)
    yord = np.digitize(eta + rng.logistic(size=n), [-0.5, 1.0, 2.5])

    lin1 = -0.2 + 0.9 * x + 0.2 * t + 0.5 * trt + u
    lin2 = -0.6 - 0.5 * x + 0.4 * t - 0.4 * trt + 0.5 * u
    lin = np.column_stack([np.zeros(n), lin1, lin2])
    p = np.exp(lin - lin.max(1, keepdims=True))
    p /= p.sum(1, keepdims=True)
    ynom = (p.cumsum(1) > rng.uniform(size=(n, 1))).argmax(1)

    expo = rng.uniform(0.25, 3.0, size=n)
    count = rng.poisson(
        expo * np.exp(-0.5 + 0.4 * x + 0.1 * t + 0.3 * trt + 0.5 * u))
    return pd.DataFrame(
        dict(id=g, time=t, x=x, trt=trt, ybin=ybin, yord=yord, ynom=ynom,
             count=count, expo=expo, u=u)
    )


def env_line() -> str:
    return f"statsmodels {statsmodels.__version__}, numpy {np.__version__}"


if os.environ.get("CATOUT_PRINT_ENV"):
    print(env_line())


def ci_frame(margins) -> pd.DataFrame:
    """summary_frame() with uniform column names and index.

    DiscreteMargins labels the upper bound "Conf. Int. Hi." while GEEMargins
    labels it "Cont. Int. Hi.", so select the columns by position.
    Multi-equation frames are re-indexed as (level position, variable):
    NominalGEE and OrdinalGEE label their blocks "y=0.0" where MNLogit says
    "y=0".
    """
    sf = margins.summary_frame()
    out = sf.iloc[:, [0, 1, 4, 5]].copy()
    out.columns = ["effect", "se", "lo", "hi"]
    if isinstance(out.index, pd.MultiIndex):
        lev0 = out.index.get_level_values(0)
        pos = pd.Index(pd.unique(lev0)).get_indexer(lev0)
        out.index = pd.MultiIndex.from_arrays(
            [pos, out.index.get_level_values(1)], names=["level", "var"])
    return out

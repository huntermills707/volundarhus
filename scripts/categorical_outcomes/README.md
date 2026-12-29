# Categorical Outcomes in statsmodels: figure and number scripts

One script per post in the series. Each script writes its PNGs into the post's
page bundle under `content/posts/` and prints every number the post quotes.

| Script | Post bundle |
|---|---|
| `p1_glm.py` | `cat_outcomes_glm` |
| `p2_margins.py` | `cat_outcomes_margins` |
| `p3_mnlogit.py` | `cat_outcomes_mnlogit` |
| `p4_ordered.py` | `cat_outcomes_ordered` |
| `p5_gee.py` | `cat_outcomes_gee` (coverage simulation: ~3 min) |
| `p6_multicat_gee.py` | `cat_outcomes_multicat_gee` |
| `p7_mgee_margins.py` | `cat_outcomes_multicat_gee_margins` |
| `p8_python_marginaleffects.py` | `cat_outcomes_python_marginaleffects` |

`_common.py` holds the plot style (the site's navy surface, a CVD-validated
four-color palette), the data loaders, and the clustered-data simulator.

## Running

The series uses features merged into statsmodels `main` in December 2026, so
install from the pinned commit until 0.16 is released:

```bash
python -m venv .venv
.venv/bin/pip install -r scripts/categorical_outcomes/requirements.txt
cd scripts/categorical_outcomes
for f in p*.py; do ../../.venv/bin/python "$f"; done
```

The UCLA data are read from the copy statsmodels ships with its test suite, so
the scripts run offline. The posts show the equivalent
`pd.read_stata("https://stats.oarc.ucla.edu/stat/data/ologit.dta")`.

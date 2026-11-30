# Example run and latency experiment

## Baseline run

The template pipeline reads 60 observations from
[`system_metrics.csv`](https://github.com/jrwebb7/cintel-06-continuous-intelligence-custom/blob/main/data/system_metrics.csv).
It calculates errors per request and response time per request. A reading
is flagged when its error rate exceeds 5% or its average latency exceeds 40 ms.

From the project root, the baseline was verified with Python 3.14 and the
committed uv lockfile.

```shell
uv sync --locked
uv run --locked python -m cintel.continuous_intelligence
```

| Measure | Result |
| --- | ---: |
| Observations | 60 |
| Flagged observations | 7 |
| Mean observation error rate | 2.65% |
| Mean observation latency | 33.71 ms |
| Overall state | STABLE |

The two overall means are below their fixed limits. The seven flags show
why a reviewer also needs the individual observations. The pipeline writes
the [baseline assessment CSV](https://github.com/jrwebb7/cintel-06-continuous-intelligence-custom/blob/main/artifacts/system_assessment.csv).

## Rolling latency experiment

I expect a trailing, request-weighted latency average over three observations
to cross 40 ms later than raw latency and stay over the limit briefly after
the raw readings return below it. The same 60 observations and the same
40 ms cutoff will be used for both comparisons.

The experiment adds one trailing three-observation value for latency. It
divides the combined response time by the combined request count, giving
each request equal weight. The first two observations have no full window.

| Signal | Observations above 40 ms | First flag | Last flag |
| --- | ---: | ---: | ---: |
| Raw latency per request | 7 | 30 | 36 |
| Three-observation latency per request | 7 | 31 | 37 |

The first flag shifted one observation later, as predicted. At observation
30, raw latency was 41.03 ms and rolling latency was 39.97 ms. At observation
37, raw latency had returned to exactly 40.00 ms and rolling latency was
still 41.20 ms. Both were at or below 40 ms by observation 38.

Smoothing shifted the alert interval by one observation. Each signal
flagged seven rows, and the baseline assessment still reported `STABLE`.
The file order serves as the time sequence for this experiment. The
source records have no timestamps, so the lag is measured in observations.

Rerun the comparison with the same command above and open the
[latency evidence CSV](https://github.com/jrwebb7/cintel-06-continuous-intelligence-custom/blob/main/artifacts/example_latency_windows.csv).

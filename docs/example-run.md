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

## Planned experiment

I expect a trailing, request-weighted latency average over three observations
to cross 40 ms later than raw latency and stay over the limit briefly after
the raw readings return below it. The same 60 observations and the same
40 ms cutoff will be used for both comparisons.

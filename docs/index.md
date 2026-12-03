# Fellowship onboarding portal monitor

James Webb (`jrwebb7`) · November 2026

## Overview

Fellowship onboarding can concentrate portal traffic near a deadline.
A coordinator needs to know when a spike warrants review and when
poor performance persists long enough to escalate. In the simulated
timeline, an isolated spike stayed at `WATCH` and a sustained slowdown
reached `DEGRADED` on its second elevated window.

[Run the monitor locally](https://github.com/jrwebb7/cintel-06-continuous-intelligence-custom#run-the-monitor)
to reproduce the chart and CSVs.

## Data

I assembled 18 simulated five-minute windows from the earlier Module 5
portal scenarios. Windows 1–6 establish a reference. The remaining
windows have twice the reference traffic across each six-window block
and include an isolated incident and a longer slowdown.
The [data card](portal-data-card.md) describes the source, fields, and
the changes made to simulate the incident.

## Methods and settings

| Earlier module | How it contributes |
| --- | --- |
| 02 · Anomaly detection | Flag a window if its error rate exceeds 3% or its average latency exceeds 150 ms. Preserve the flags for each signal. |
| 03 · Signal design | Divide errors and total response time by requests to compare service quality at different traffic levels. |
| 04 · Rolling monitoring | Combine counts and durations across the last three windows before dividing by the request count. The first two observations have no full rolling window. |
| 05 · Drift detection | Compare each signal with the six-window reference. A worsening of more than 0.50 percentage points for errors or 10 ms for latency counts as a departure. |

The reference is request-weighted. It uses the sum of errors and the
sum of response time divided by the total number of requests.
The rolling comparison uses the same weighting. For each metric,
escalation requires both the three-window rolling value and at least
two of the individual monitored windows within that span to exceed the
same drift cutoff.

| State | Meaning |
| --- | --- |
| REFERENCE | The window contributes to the initial baseline. |
| STABLE | The point and drift alert conditions are clear. |
| WATCH | A point anomaly, individual departure, or rolling departure merits review. |
| DEGRADED | A rolling departure is corroborated by at least two monitored windows for the same metric. |

## Custom modifications

The [example run and rolling latency experiment](example-run.md) records
the course baseline and the first modification. On the original data,
a three-observation rolling average delayed both the first and last
latency flags by one observation. The portal monitor adds explicit
checks for both individual anomalies and sustained drift.

## Results

The six reference windows averaged **100.12 ms per request** with
an **error rate of 0.54%**. Of 12 monitored windows, three were
`STABLE`, four were `WATCH`, and five were `DEGRADED`. One window
crossed the fixed point limits.

![Two line charts showing a point spike at window 9, recovery, and five degraded windows starting at window 14.](images/onboarding-portal-monitor.png)

The shaded area marks the reference. Dashed lines show each drift
cutoff. The X marks the point anomaly and diamonds mark windows that
satisfied the persistence rule.

| Window | Observation | State |
| --- | --- | --- |
| 7–8 | Traffic increased and both rates stayed near reference. | STABLE |
| 9 | Latency reached 185 ms per request and the error rate reached 6.00%. | WATCH |
| 10–11 | Raw rates recovered. Window 9 still contributed to the rolling average. | WATCH |
| 12 | The spike rolled out of the trailing window. | STABLE |
| 13 | The sustained episode started at 125 ms per request and 2.00% errors. | WATCH |
| 14–18 | At window 14, trailing latency reached 117.37 ms and trailing errors reached 1.52%. Both departures persisted. | DEGRADED |

## Interpretation

A rolling cutoff alone would have treated window 9 as elevated for
three successive comparisons because the same spike appears in each
overlapping window. Checking the underlying observations kept the
incident at `WATCH`. The repeated slowdown crossed both drift cutoffs
and reached `DEGRADED` one five-minute interval after it began.
Every individual reading in the sustained episode stayed below both
fixed point limits, so the reference comparison added an alert the
fixed limits missed.

## Limitations and next steps

This example has a short, simulated reference and two deliberately
designed incidents. Its results describe how the chosen rules behave
on this timeline. A longer evaluation could estimate false alerts
and detection delays across typical traffic patterns. With request-level
data, I would also check a latency percentile to see whether a minority
of requests remain slow even when the mean looks healthy.

## Reproduce and review

After setting up the environment, run the custom monitor from the
repository root.

```shell
uv run --locked python -m cintel.portal_monitor
```

The terminal summary should report `first_degraded_window` of `14` and
`latest_state` of `DEGRADED`. Open the chart at
`docs/images/onboarding-portal-monitor.png` and trace windows 9–14 in the
full monitoring history to see how the state changes as the spike clears
and the sustained slowdown begins.

The tests check that the isolated spike stays at `WATCH`, that sustained
degradation first appears at window 14, and that an invalid zero-request
window is rejected before the rate calculations.

- [Full monitoring history](https://github.com/jrwebb7/cintel-06-continuous-intelligence-custom/blob/main/artifacts/portal_monitoring.csv)
- [Flagged windows](https://github.com/jrwebb7/cintel-06-continuous-intelligence-custom/blob/main/artifacts/portal_alerts.csv)
- [Overall assessment](https://github.com/jrwebb7/cintel-06-continuous-intelligence-custom/blob/main/artifacts/portal_assessment.csv)
- [GitHub repository and run instructions](https://github.com/jrwebb7/cintel-06-continuous-intelligence-custom)
- [Course project instructions](project-instructions.md)

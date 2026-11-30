# Fellowship Onboarding Portal Monitor

[![Python 3.14](https://img.shields.io/badge/python-3.14%2B-blue?logo=python)](pyproject.toml)
[![CI](https://github.com/jrwebb7/cintel-06-continuous-intelligence-custom/actions/workflows/ci-python-zensical.yml/badge.svg)](https://github.com/jrwebb7/cintel-06-continuous-intelligence-custom/actions/workflows/ci-python-zensical.yml)
[![Documentation](https://img.shields.io/badge/docs-site-blue?logo=github)](https://jrwebb7.github.io/cintel-06-continuous-intelligence-custom/)

James Webb (`jrwebb7`) · November 2026

Can a fellowship onboarding portal tell a short outage from a slowdown
that needs escalation? This project uses synthetic service windows to
combine fixed anomaly limits, per-request signals, trailing averages,
and a reference-period comparison.

## Run the monitor

Install Git and uv following the [Professional Python Workflow Guide](https://denisecase.github.io/pro-analytics-02/).
In a terminal, run these commands from the directory where you keep
your projects.

```shell
git clone https://github.com/jrwebb7/cintel-06-continuous-intelligence-custom.git
cd cintel-06-continuous-intelligence-custom
uv python install
uv sync --locked
uv run --locked python -m cintel.portal_monitor
```

The monitor reads [18 simulated five-minute windows](data/onboarding_portal_timeline.csv)
and prints the reference metrics, alert counts, first degradation
window, and latest state. It writes these outputs from the project root.

| File | Contents |
| --- | --- |
| [portal_monitoring.csv](artifacts/portal_monitoring.csv) | All windows with the raw and rolling signals, flags, and states |
| [portal_alerts.csv](artifacts/portal_alerts.csv) | Windows flagged as WATCH or DEGRADED |
| [portal_assessment.csv](artifacts/portal_assessment.csv) | One-row summary with the latest state and first degradation window |

## Results

The isolated spike at window 9 reached 185 ms per request and a 6.00%
error rate. It stayed at `WATCH` and the monitor returned to `STABLE`
at window 12. Sustained degradation began at window 13. The monitor
escalated to `DEGRADED` at window 14, after a second consecutive
window with elevated latency and errors.

![Line charts of latency and error rate showing a point anomaly at window 9 and sustained degradation starting at window 14.](docs/images/onboarding-portal-monitor.png)

## Example and experiment

```shell
uv run --locked python -m cintel.continuous_intelligence
```

This command reruns the template data and the three-observation latency
experiment. Both latency signals flagged seven observations at 40 ms.
The rolling signal moved the first flag from observation 30 to 31.
See the [baseline run and experiment](docs/example-run.md) for the
prediction, the comparison table, and the evidence CSVs.

To explore the template thresholds interactively, run
`uv run --locked marimo run src/cintel/app.py` from the project root.

## Verify and build

```shell
uv run --locked python -m pytest
uv run --locked ty check
uv run --locked python -m zensical build
```

## Project links

- [Published report and interpretation](https://jrwebb7.github.io/cintel-06-continuous-intelligence-custom/)
- [Data card and simulation design](docs/portal-data-card.md)
- [Denise Case's Module 6 template](https://github.com/denisecase/cintel-06-continuous-intelligence)
- [GitHub Actions](https://github.com/jrwebb7/cintel-06-continuous-intelligence-custom/actions)
- [AI use](AI_USE.md) and [license](LICENSE)

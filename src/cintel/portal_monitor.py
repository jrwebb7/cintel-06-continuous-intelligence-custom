"""Assess fellowship onboarding portal performance across simulated windows.

Author: jrwebb7
Date: 2026-11
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Final

from matplotlib.figure import Figure
import polars as pl

from cintel.utils_system import (
    compute_rolling_metrics,
    design_signals,
    load_system_metrics,
)

DATA_FILE: Final = Path("data/onboarding_portal_timeline.csv")
ARTIFACTS_DIR: Final = Path("artifacts")
CHART_FILE: Final = Path("docs/images/onboarding-portal-monitor.png")
INPUT_COLUMNS: Final = ("window", "period", "requests", "errors", "total_latency_ms")
REFERENCE_PERIOD: Final = "reference"
WINDOW_SIZE: Final = 3
REQUIRED_DRIFT_WINDOWS: Final = 2
POINT_ERROR_LIMIT: Final = 0.03
POINT_LATENCY_LIMIT_MS: Final = 150.0
ERROR_DRIFT_DELTA: Final = 0.005
LATENCY_DRIFT_DELTA_MS: Final = 10.0


@dataclass(frozen=True)
class ReferenceRates:
    """Hold the request-weighted estimates for the reference period."""

    error_rate: float
    latency_ms: float


def _validate_and_order(metrics: pl.DataFrame) -> pl.DataFrame:
    missing = sorted(set(INPUT_COLUMNS) - set(metrics.columns))
    if missing:
        raise ValueError(f"Missing portal metric columns: {', '.join(missing)}")

    schema = metrics.schema
    if not all(
        schema[field].is_integer() for field in ("window", "requests", "errors")
    ):
        raise ValueError("Window, requests, and errors must be integers.")
    if schema["period"] != pl.String or not schema["total_latency_ms"].is_numeric():
        raise ValueError("Period must be text and total latency must be numeric.")

    ordered = metrics.select(*INPUT_COLUMNS).sort("window")
    latency = pl.col("total_latency_ms")
    invalid = ordered.filter(
        pl.any_horizontal(pl.all().is_null())
        | (pl.col("period").str.strip_chars() == "")
        | (pl.col("requests") <= 0)
        | (pl.col("errors") < 0)
        | (pl.col("errors") > pl.col("requests"))
        | ~latency.is_finite()
        | (latency < 0)
    )
    if invalid.height:
        raise ValueError(
            "Each window needs a period and valid, finite request metrics."
        )

    reference_count = ordered.filter(pl.col("period") == REFERENCE_PERIOD).height
    if reference_count < WINDOW_SIZE or reference_count == ordered.height:
        raise ValueError(
            "Provide at least three reference windows and a monitored window."
        )
    if not (ordered.head(reference_count)["period"] == REFERENCE_PERIOD).all():
        raise ValueError("Reference windows must precede the monitored windows.")
    windows = ordered["window"].to_list()
    if windows[0] < 1 or windows != list(range(windows[0], windows[0] + len(windows))):
        raise ValueError("Window numbers must be positive, unique, and consecutive.")

    return ordered


def monitor_portal(metrics: pl.DataFrame) -> tuple[pl.DataFrame, ReferenceRates]:
    """Calculate point flags, rolling drift, and the state of each window."""
    ordered = _validate_and_order(metrics)
    reference_metrics = ordered.filter(pl.col("period") == REFERENCE_PERIOD)
    reference_requests = pl.col("requests").cast(pl.Float64).sum()
    error_rate, latency_ms = reference_metrics.select(
        pl.col("errors").cast(pl.Float64).sum() / reference_requests,
        pl.col("total_latency_ms").cast(pl.Float64).sum() / reference_requests,
    ).row(0)
    reference = ReferenceRates(error_rate, latency_ms)

    individual = design_signals(ordered).select("error_rate", "avg_latency_ms")
    rolling_requests = pl.col("requests_rolling_mean")
    signals = (
        compute_rolling_metrics(ordered.hstack(individual), WINDOW_SIZE)
        .with_columns(
            (pl.col("errors_rolling_mean") / rolling_requests).alias(
                "rolling_error_rate"
            ),
            (pl.col("latency_rolling_mean") / rolling_requests).alias(
                "rolling_latency_ms"
            ),
        )
        .drop("requests_rolling_mean", "errors_rolling_mean", "latency_rolling_mean")
    )

    is_reference = pl.col("period") == REFERENCE_PERIOD
    error_drift_limit = reference.error_rate + ERROR_DRIFT_DELTA
    latency_drift_limit = reference.latency_ms + LATENCY_DRIFT_DELTA_MS
    flags = signals.with_columns(
        (pl.col("error_rate") > POINT_ERROR_LIMIT).alias("error_limit_flag"),
        (pl.col("avg_latency_ms") > POINT_LATENCY_LIMIT_MS).alias("latency_limit_flag"),
        (~is_reference & (pl.col("error_rate") > error_drift_limit)).alias(
            "error_drift_flag"
        ),
        (~is_reference & (pl.col("avg_latency_ms") > latency_drift_limit)).alias(
            "latency_drift_flag"
        ),
        (pl.col("rolling_error_rate") > error_drift_limit)
        .fill_null(False)
        .alias("rolling_error_drift"),
        (pl.col("rolling_latency_ms") > latency_drift_limit)
        .fill_null(False)
        .alias("rolling_latency_drift"),
    ).with_columns(
        pl.any_horizontal("error_limit_flag", "latency_limit_flag").alias(
            "point_anomaly"
        ),
        pl.col("error_drift_flag")
        .cast(pl.UInt32)
        .rolling_sum(WINDOW_SIZE)
        .fill_null(0)
        .alias("error_drift_windows"),
        pl.col("latency_drift_flag")
        .cast(pl.UInt32)
        .rolling_sum(WINDOW_SIZE)
        .fill_null(0)
        .alias("latency_drift_windows"),
    )

    error_persistent = pl.col("rolling_error_drift") & (
        pl.col("error_drift_windows") >= REQUIRED_DRIFT_WINDOWS
    )
    latency_persistent = pl.col("rolling_latency_drift") & (
        pl.col("latency_drift_windows") >= REQUIRED_DRIFT_WINDOWS
    )
    watch = pl.any_horizontal(
        "point_anomaly",
        "error_drift_flag",
        "latency_drift_flag",
        "rolling_error_drift",
        "rolling_latency_drift",
    )
    return (
        flags.with_columns(
            pl.when(is_reference)
            .then(pl.lit("REFERENCE"))
            .when(error_persistent | latency_persistent)
            .then(pl.lit("DEGRADED"))
            .when(watch)
            .then(pl.lit("WATCH"))
            .otherwise(pl.lit("STABLE"))
            .alias("state")
        ),
        reference,
    )


def summarize_portal(history: pl.DataFrame, reference: ReferenceRates) -> pl.DataFrame:
    """Summarize post-reference flags, first degradation, and latest state."""
    active = history.filter(pl.col("period") != REFERENCE_PERIOD)
    state = pl.col("state")
    degraded = state == "DEGRADED"
    return active.select(
        pl.lit(reference.error_rate).alias("reference_error_rate"),
        pl.lit(reference.latency_ms).alias("reference_latency_ms"),
        pl.len().alias("monitored_windows"),
        pl.col("point_anomaly").sum().alias("point_anomalies"),
        (state == "WATCH").sum().alias("watch_windows"),
        degraded.sum().alias("degraded_windows"),
        pl.col("window").filter(degraded).first().alias("first_degraded_window"),
        state.last().alias("latest_state"),
    )


def plot_portal(history: pl.DataFrame, reference: ReferenceRates) -> Figure:
    """Plot raw values, rolling estimates, drift cutoffs, and state markers."""
    figure = Figure(figsize=(10, 6.3), layout="constrained")
    figure.suptitle(
        "Fellowship onboarding portal performance", fontsize=18, weight="bold"
    )
    axes = figure.subplots(nrows=2, sharex=True)
    windows = history["window"].to_list()
    reference_end = history.filter(pl.col("period") == REFERENCE_PERIOD).item(
        -1, "window"
    )
    degraded = history.filter(pl.col("state") == "DEGRADED")
    spikes = history.filter(pl.col("point_anomaly"))
    panels = (
        (
            "avg_latency_ms",
            "rolling_latency_ms",
            "Latency (ms per request)",
            1.0,
            reference.latency_ms + LATENCY_DRIFT_DELTA_MS,
        ),
        (
            "error_rate",
            "rolling_error_rate",
            "Error rate (% of requests)",
            100.0,
            reference.error_rate + ERROR_DRIFT_DELTA,
        ),
    )
    for axis, (raw, rolling, label, scale, cutoff) in zip(axes, panels, strict=True):
        axis.axvspan(
            windows[0] - 0.5,
            reference_end + 0.5,
            color="#e6edf4",
            label="Reference",
        )
        axis.plot(
            windows,
            (history[raw] * scale).to_list(),
            color="#607080",
            marker="o",
            markersize=3.5,
            linewidth=1.25,
            label="Individual window",
        )
        axis.plot(
            windows,
            (history[rolling] * scale).to_list(),
            color="#006c70",
            linewidth=2.35,
            label="Three-window average",
        )
        axis.axhline(
            cutoff * scale,
            color="#9a6700",
            linestyle="--",
            linewidth=1.25,
            label="Drift cutoff",
        )
        axis.scatter(
            spikes["window"].to_list(),
            (spikes[raw] * scale).to_list(),
            color="#933e1a",
            marker="x",
            s=56,
            zorder=4,
            label="Point anomaly",
        )
        axis.scatter(
            degraded["window"].to_list(),
            (degraded[rolling] * scale).to_list(),
            color="#a72b3c",
            marker="D",
            s=27,
            zorder=4,
            label="Degraded",
        )
        axis.set_ylabel(label)
        axis.spines[["top", "right"]].set_visible(False)
        axis.set_axisbelow(True)
        axis.grid(axis="y", color="#e1e7ee")
    axes[0].legend(loc="upper left", ncols=2, frameon=False, fontsize=9)
    axes[-1].set_xticks(windows[:: max(1, len(windows) // 12)])
    axes[-1].set_xlabel("Simulated five-minute window")
    return figure


def main() -> None:
    """Run the portal monitor and write its evidence CSVs and figure."""
    history, reference = monitor_portal(load_system_metrics(DATA_FILE))
    assessment = summarize_portal(history, reference)
    alerts = history.filter(pl.col("state").is_in(["WATCH", "DEGRADED"]))
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    CHART_FILE.parent.mkdir(parents=True, exist_ok=True)
    plot_portal(history, reference).savefig(CHART_FILE, dpi=145)
    history.write_csv(ARTIFACTS_DIR / "portal_monitoring.csv", float_precision=6)
    alerts.write_csv(ARTIFACTS_DIR / "portal_alerts.csv", float_precision=6)
    assessment.write_csv(ARTIFACTS_DIR / "portal_assessment.csv", float_precision=6)
    print(assessment)
    print(f"Wrote monitoring evidence to {ARTIFACTS_DIR} and {CHART_FILE}.")


if __name__ == "__main__":
    main()

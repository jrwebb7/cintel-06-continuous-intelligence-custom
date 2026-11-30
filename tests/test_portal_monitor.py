import polars as pl
import pytest

from cintel.portal_monitor import DATA_FILE, monitor_portal, summarize_portal


def test_spike_and_sustained_drift_produce_distinct_states() -> None:
    history, reference = monitor_portal(pl.read_csv(DATA_FILE).reverse())
    by_window = dict(history.select("window", "state").iter_rows())
    assert reference.error_rate == pytest.approx(33 / 6100)
    assert history["rolling_latency_ms"].null_count() == 2
    assert history.filter(pl.col("point_anomaly"))["window"].to_list() == [9]
    assert by_window[7] == by_window[8] == "STABLE"
    assert by_window[9] == by_window[10] == by_window[11] == "WATCH"
    assert by_window[12] == "STABLE"
    assert by_window[13] == "WATCH"
    assert by_window[14] == "DEGRADED"
    assert history.filter(pl.col("window") == 14).item(0, "rolling_latency_ms") == (
        pytest.approx((204000 + 250000 + 243200) / (2040 + 2000 + 1900))
    )
    assessment = summarize_portal(history, reference)
    assert assessment.item(0, "first_degraded_window") == 14
    assert assessment.item(0, "degraded_windows") == 5
    assert assessment.item(0, "latest_state") == "DEGRADED"


def test_zero_request_window_is_rejected_before_calculating_rates() -> None:
    metrics = pl.read_csv(DATA_FILE).with_columns(
        pl.when(pl.col("window") == 12)
        .then(0)
        .otherwise(pl.col("requests"))
        .alias("requests")
    )
    with pytest.raises(ValueError, match="valid, finite request metrics"):
        monitor_portal(metrics)

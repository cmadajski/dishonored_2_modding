import pytest

from tools.timings import measure


def csv_rows(spikes=None):
    yield "os,cpu,gpu"
    yield "fps,frametime,elapsed"
    elapsed = 0
    for i in range(6200):
        ms = (spikes or {}).get(i, 10)
        elapsed += ms * 1_000_000
        yield f"{1000 / ms},{ms},{elapsed}"


def test_constant():
    result = measure(csv_rows())
    assert result["timing_only"] == "pass"
    assert result["frames_completed"] == 6000
    assert result["min_rolling_fps"] == 100
    assert result["p99_ms"] == 10


def test_percentile_hides_spikes():
    result = measure(csv_rows({150: 40}))
    assert result["timing_only"] == "review"
    assert result["over_60hz_budget"] == result["over_33_33ms"] == 1
    # Straddles two wall-clock seconds; neither fixed bin alone catches it.
    result = measure(csv_rows({175: 510}))
    assert result["p99_ms"] == 10
    assert result["min_rolling_fps"] == 50
    assert result["timing_only"] == "fail"


def test_bad_logs():
    rows = list(csv_rows())
    for bad in (rows[:100], rows[1::2], rows[:201] + rows[202:], rows + rows,
                rows + ["1,nan,62010000000"], ["avg_fps,average_ms"]):
        with pytest.raises(ValueError):
            measure(bad)

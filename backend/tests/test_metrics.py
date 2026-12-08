from app.services.metrics import percentile, simple_match


def test_percentile_empty() -> None:
    assert percentile([], 95) == 0.0


def test_percentile_single_value() -> None:
    assert percentile([42.0], 95) == 42.0


def test_percentile_p50() -> None:
    # Sorted: [10, 20, 30, 40]
    assert percentile([10, 20, 30, 40], 50) == 25.0


def test_percentile_p95_interpolates() -> None:
    values = [10, 20, 30, 40, 50]
    # rank = 0.95 * 4 = 3.8 => between 40 and 50
    assert percentile(values, 95) == 48.0


def test_simple_match_normalizes_case_and_whitespace() -> None:
    assert simple_match("  Hello   World  ", "hello world") is True
    assert simple_match("Hello", "Goodbye") is False

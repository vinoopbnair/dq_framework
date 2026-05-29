import pandas as pd
import pytest

from dq_framework.checks.row_count_check import RowCountCheck


@pytest.fixture
def df_5():
    return pd.DataFrame({"a": range(5)})


def test_count_within_range_passes(df_5):
    result = RowCountCheck(min_count=1, max_count=10).run(df_5)
    assert result.passed is True


def test_count_below_min_fails(df_5):
    result = RowCountCheck(min_count=10, max_count=100).run(df_5)
    assert result.passed is False


def test_count_above_max_fails(df_5):
    result = RowCountCheck(min_count=1, max_count=3).run(df_5)
    assert result.passed is False


def test_count_exactly_at_min_passes():
    df = pd.DataFrame({"a": range(5)})
    result = RowCountCheck(min_count=5, max_count=10).run(df)
    assert result.passed is True


def test_count_exactly_at_max_passes():
    df = pd.DataFrame({"a": range(5)})
    result = RowCountCheck(min_count=1, max_count=5).run(df)
    assert result.passed is True


def test_empty_dataframe_within_range_passes():
    df = pd.DataFrame({"a": []})
    result = RowCountCheck(min_count=0, max_count=100).run(df)
    assert result.passed is True


def test_empty_dataframe_below_min_fails():
    df = pd.DataFrame({"a": []})
    result = RowCountCheck(min_count=1, max_count=100).run(df)
    assert result.passed is False


def test_metadata_contains_counts(df_5):
    result = RowCountCheck(min_count=1, max_count=10).run(df_5)
    assert result.metadata["row_count"] == 5
    assert result.metadata["min"] == 1
    assert result.metadata["max"] == 10


def test_check_name(df_5):
    result = RowCountCheck(min_count=1, max_count=10).run(df_5)
    assert result.check_name == "row_count_check"


def test_default_severity_is_error(df_5):
    result = RowCountCheck(min_count=1, max_count=10).run(df_5)
    assert result.severity == "error"

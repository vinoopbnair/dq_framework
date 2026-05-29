import pandas as pd
import pytest

from dq_framework.checks.value_range_check import ValueRangeCheck


@pytest.fixture
def df():
    return pd.DataFrame({"score": [0.0, 25.0, 50.0, 75.0, 100.0]})


def test_all_values_in_range_passes(df):
    result = ValueRangeCheck(column="score", min_value=0.0, max_value=100.0).run(df)
    assert result.passed is True


def test_value_below_min_fails():
    df = pd.DataFrame({"score": [5.0, -1.0, 10.0]})
    result = ValueRangeCheck(column="score", min_value=0.0, max_value=100.0).run(df)
    assert result.passed is False
    assert result.metadata["below_min"] == 1
    assert result.metadata["violations"] == 1


def test_value_above_max_fails():
    df = pd.DataFrame({"score": [50.0, 101.0, 200.0]})
    result = ValueRangeCheck(column="score", min_value=0.0, max_value=100.0).run(df)
    assert result.passed is False
    assert result.metadata["above_max"] == 2
    assert result.metadata["violations"] == 2


def test_boundary_values_are_inclusive():
    df = pd.DataFrame({"score": [0.0, 100.0]})
    result = ValueRangeCheck(column="score", min_value=0.0, max_value=100.0).run(df)
    assert result.passed is True


def test_violations_on_both_sides():
    df = pd.DataFrame({"score": [-5.0, 50.0, 150.0]})
    result = ValueRangeCheck(column="score", min_value=0.0, max_value=100.0).run(df)
    assert result.passed is False
    assert result.metadata["violations"] == 2
    assert result.metadata["below_min"] == 1
    assert result.metadata["above_max"] == 1


def test_nan_values_are_ignored():
    import numpy as np
    df = pd.DataFrame({"score": [10.0, float("nan"), 50.0]})
    result = ValueRangeCheck(column="score", min_value=0.0, max_value=100.0).run(df)
    assert result.passed is True


def test_metadata_includes_bounds(df):
    result = ValueRangeCheck(column="score", min_value=0.0, max_value=100.0).run(df)
    assert result.metadata["min"] == 0.0
    assert result.metadata["max"] == 100.0
    assert result.metadata["column"] == "score"


def test_missing_column_returns_failed_result(df):
    result = ValueRangeCheck(column="nonexistent", min_value=0.0, max_value=100.0).run(df)
    assert result.passed is False
    assert "nonexistent" in result.message


def test_check_name(df):
    result = ValueRangeCheck(column="score", min_value=0.0, max_value=100.0).run(df)
    assert result.check_name == "value_range_check"


def test_default_severity_is_error(df):
    result = ValueRangeCheck(column="score", min_value=0.0, max_value=100.0).run(df)
    assert result.severity == "error"

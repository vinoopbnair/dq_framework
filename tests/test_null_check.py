import pandas as pd
import pytest

from dq_framework.checks.null_check import NullCheck


@pytest.fixture
def df():
    return pd.DataFrame({
        "id":    [1,    2,    3,    4,    5],
        "name":  ["a",  "b",  None, None, None],   # 60% null
        "score": [1.0,  None, 3.0,  None, 5.0],    # 40% null
        "flag":  [True, True, True, True, True],    # 0% null
    })


def test_no_nulls_passes():
    clean = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
    result = NullCheck(columns=["a", "b"]).run(clean)
    assert result.passed is True
    assert result.check_name == "null_check"


def test_column_exceeds_threshold_fails(df):
    result = NullCheck(columns=["name"], threshold=0.5).run(df)
    assert result.passed is False
    assert "name" in result.metadata["violations"]


def test_column_below_threshold_passes(df):
    # name is 60% null — threshold=0.7 means up to 70% allowed
    result = NullCheck(columns=["name"], threshold=0.7).run(df)
    assert result.passed is True


def test_default_threshold_zero_any_null_fails(df):
    result = NullCheck(columns=["score"]).run(df)
    assert result.passed is False


def test_threshold_one_always_passes(df):
    result = NullCheck(columns=["name", "score"], threshold=1.0).run(df)
    assert result.passed is True


def test_multiple_columns_partial_violation(df):
    # name=60% null (exceeds 0.5), score=40% null (below 0.5), flag=0%
    result = NullCheck(columns=["name", "score", "flag"], threshold=0.5).run(df)
    assert result.passed is False
    assert "name" in result.metadata["violations"]
    assert "score" not in result.metadata["violations"]
    assert "flag" not in result.metadata["violations"]


def test_metadata_contains_null_rates(df):
    result = NullCheck(columns=["name"], threshold=0.0).run(df)
    assert "violations" in result.metadata
    assert "threshold" in result.metadata
    assert result.metadata["violations"]["name"] == pytest.approx(0.6)


def test_missing_column_returns_failed_result(df):
    result = NullCheck(columns=["nonexistent"]).run(df)
    assert result.passed is False
    assert "nonexistent" in result.message


def test_default_severity_is_error():
    result = NullCheck(columns=["a"]).run(pd.DataFrame({"a": [1]}))
    assert result.severity == "error"


def test_custom_severity():
    result = NullCheck(columns=["a"], severity="warn").run(pd.DataFrame({"a": [1]}))
    assert result.severity == "warn"

import pandas as pd
import pytest

from dq_framework.checks.uniqueness_check import UniquenessCheck


def test_unique_single_column_passes():
    df = pd.DataFrame({"id": [1, 2, 3, 4]})
    result = UniquenessCheck(columns=["id"]).run(df)
    assert result.passed is True


def test_duplicate_single_column_fails():
    df = pd.DataFrame({"id": [1, 2, 2, 3]})
    result = UniquenessCheck(columns=["id"]).run(df)
    assert result.passed is False
    assert result.metadata["duplicate_count"] == 1


def test_unique_composite_key_passes():
    df = pd.DataFrame({"date": ["2024-01-01", "2024-01-01", "2024-01-02"],
                       "user": ["alice", "bob", "alice"]})
    result = UniquenessCheck(columns=["date", "user"]).run(df)
    assert result.passed is True


def test_duplicate_composite_key_fails():
    df = pd.DataFrame({"date": ["2024-01-01", "2024-01-01"],
                       "user": ["alice", "alice"]})
    result = UniquenessCheck(columns=["date", "user"]).run(df)
    assert result.passed is False
    assert result.metadata["duplicate_count"] == 1


def test_empty_dataframe_passes():
    df = pd.DataFrame({"id": []})
    result = UniquenessCheck(columns=["id"]).run(df)
    assert result.passed is True


def test_metadata_has_row_counts():
    df = pd.DataFrame({"id": [1, 1, 2, 3, 3]})
    result = UniquenessCheck(columns=["id"]).run(df)
    assert result.metadata["total_rows"] == 5
    assert result.metadata["unique_rows"] == 3
    assert result.metadata["duplicate_count"] == 2


def test_check_name():
    result = UniquenessCheck(columns=["id"]).run(pd.DataFrame({"id": [1]}))
    assert result.check_name == "uniqueness_check"


def test_missing_column_returns_failed_result():
    df = pd.DataFrame({"a": [1, 2]})
    result = UniquenessCheck(columns=["nonexistent"]).run(df)
    assert result.passed is False
    assert "nonexistent" in result.message


def test_default_severity_is_error():
    result = UniquenessCheck(columns=["id"]).run(pd.DataFrame({"id": [1]}))
    assert result.severity == "error"

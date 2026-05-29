"""
Integration tests — DQRunner with multiple real built-in checks.

These tests exercise the full stack: real DataFrames, real checks,
real runner, real report. No mocks.
"""

import pandas as pd
import pytest

from dq_framework import (
    DQCheckRegistry,
    DQReport,
    DQRunner,
    NullCheck,
    RowCountCheck,
    SchemaCheck,
    UniquenessCheck,
    ValueRangeCheck,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def clean_df():
    """DataFrame that satisfies all checks below."""
    return pd.DataFrame({
        "user_id": [1, 2, 3, 4, 5],
        "email":   ["a@x.com", "b@x.com", "c@x.com", "d@x.com", "e@x.com"],
        "score":   [10.0, 20.0, 30.0, 40.0, 50.0],
    })


@pytest.fixture
def dirty_df():
    """DataFrame that violates null, uniqueness, and value-range checks."""
    return pd.DataFrame({
        "user_id": [1, 1, 3, 4, 5],        # duplicate → uniqueness fails
        "email":   ["a@x.com", None, None, "d@x.com", "e@x.com"],  # 40% null → null fails
        "score":   [10.0, 20.0, 30.0, 40.0, 999.0],  # 999 out of range → value range fails
    })


@pytest.fixture
def checks(clean_df):
    """Standard suite of checks calibrated against clean_df."""
    return [
        NullCheck(columns=["user_id", "email", "score"], threshold=0.0),
        UniquenessCheck(columns=["user_id"]),
        RowCountCheck(min_count=1, max_count=1000),
        SchemaCheck(expected_schema={
            "user_id": str(clean_df["user_id"].dtype),
            "email":   str(clean_df["email"].dtype),
            "score":   str(clean_df["score"].dtype),
        }),
        ValueRangeCheck(column="score", min_value=0.0, max_value=100.0),
    ]


# ---------------------------------------------------------------------------
# All-pass scenario
# ---------------------------------------------------------------------------

def test_all_checks_pass_on_clean_data(clean_df, checks):
    report = DQRunner(checks=checks).run(clean_df)
    assert isinstance(report, DQReport)
    assert report.passed is True
    assert len(report.results) == 5
    assert all(r.passed for r in report.results)


def test_report_contains_result_for_every_check(clean_df, checks):
    report = DQRunner(checks=checks).run(clean_df)
    names = [r.check_name for r in report.results]
    assert "null_check"        in names
    assert "uniqueness_check"  in names
    assert "row_count_check"   in names
    assert "schema_check"      in names
    assert "value_range_check" in names


# ---------------------------------------------------------------------------
# Dirty data scenario
# ---------------------------------------------------------------------------

def test_dirty_data_flips_overall_to_false(dirty_df, checks):
    report = DQRunner(checks=checks).run(dirty_df)
    assert report.passed is False


def test_null_check_fails_on_dirty_data(dirty_df, checks):
    report = DQRunner(checks=checks).run(dirty_df)
    null_result = next(r for r in report.results if r.check_name == "null_check")
    assert null_result.passed is False
    assert "email" in null_result.metadata["violations"]


def test_uniqueness_check_fails_on_dirty_data(dirty_df, checks):
    report = DQRunner(checks=checks).run(dirty_df)
    uniq_result = next(r for r in report.results if r.check_name == "uniqueness_check")
    assert uniq_result.passed is False
    assert uniq_result.metadata["duplicate_count"] == 1


def test_value_range_check_fails_on_dirty_data(dirty_df, checks):
    report = DQRunner(checks=checks).run(dirty_df)
    range_result = next(r for r in report.results if r.check_name == "value_range_check")
    assert range_result.passed is False
    assert range_result.metadata["above_max"] == 1


def test_row_count_passes_on_dirty_data(dirty_df, checks):
    # dirty_df still has 5 rows — row count check should still pass
    report = DQRunner(checks=checks).run(dirty_df)
    rc_result = next(r for r in report.results if r.check_name == "row_count_check")
    assert rc_result.passed is True


def test_partial_failures_counted_correctly(dirty_df, checks):
    report = DQRunner(checks=checks).run(dirty_df)
    failed = [r for r in report.results if not r.passed]
    passed = [r for r in report.results if r.passed]
    assert len(failed) == 3   # null, uniqueness, value_range
    assert len(passed) == 2   # row_count, schema


# ---------------------------------------------------------------------------
# Registry integration
# ---------------------------------------------------------------------------

def test_registry_driven_runner(clean_df):
    registry = DQCheckRegistry()
    registry.register(NullCheck)
    registry.register(RowCountCheck)

    runner = DQRunner(checks=[
        registry.get("null_check")(columns=["user_id"], threshold=0.0),
        registry.get("row_count_check")(min_count=1, max_count=100),
    ])

    report = runner.run(clean_df)
    assert report.passed is True
    assert len(report.results) == 2


# ---------------------------------------------------------------------------
# Severity mix
# ---------------------------------------------------------------------------

def test_warn_severity_still_flips_overall(clean_df):
    """overall passed = False even when all failing checks are severity=warn."""
    df = pd.DataFrame({"score": [-1.0, 50.0, 200.0]})
    runner = DQRunner(checks=[
        ValueRangeCheck(column="score", min_value=0.0, max_value=100.0, severity="warn"),
    ])
    report = runner.run(df)
    assert report.passed is False
    assert report.results[0].severity == "warn"

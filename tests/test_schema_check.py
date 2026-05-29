import pandas as pd
import pytest

from dq_framework.checks.schema_check import SchemaCheck


@pytest.fixture
def df():
    return pd.DataFrame({
        "id":    [1, 2, 3],
        "name":  ["a", "b", "c"],
        "score": [1.0, 2.0, 3.0],
    })


# Use actual dtype strings pandas 2.x produces
EXPECTED = {"id": "int64", "name": "str", "score": "float64"}


def test_matching_schema_passes(df):
    result = SchemaCheck(expected_schema=EXPECTED).run(df)
    assert result.passed is True


def test_missing_column_fails(df):
    schema = {"id": "int64", "name": "object", "score": "float64", "missing_col": "bool"}
    result = SchemaCheck(expected_schema=schema).run(df)
    assert result.passed is False
    assert "missing_col" in result.metadata["missing_columns"]


def test_wrong_dtype_fails(df):
    schema = {"id": "float64", "name": "str", "score": "float64"}
    result = SchemaCheck(expected_schema=schema).run(df)
    assert result.passed is False
    assert "id" in result.metadata["dtype_mismatches"]
    assert result.metadata["dtype_mismatches"]["id"]["expected"] == "float64"
    assert result.metadata["dtype_mismatches"]["id"]["actual"] == "int64"


def test_extra_columns_are_not_a_failure(df):
    # expected_schema only checks the named columns — extra cols in df are OK
    schema = {"id": "int64"}
    result = SchemaCheck(expected_schema=schema).run(df)
    assert result.passed is True
    assert "name" in result.metadata["extra_columns"]
    assert "score" in result.metadata["extra_columns"]


def test_multiple_violations_all_reported(df):
    schema = {"id": "float64", "nonexistent": "bool"}
    result = SchemaCheck(expected_schema=schema).run(df)
    assert result.passed is False
    assert "nonexistent" in result.metadata["missing_columns"]
    assert "id" in result.metadata["dtype_mismatches"]


def test_empty_dataframe_matching_schema_passes():
    df = pd.DataFrame({"id": pd.array([], dtype="int64")})
    actual_dtype = str(df["id"].dtype)
    result = SchemaCheck(expected_schema={"id": actual_dtype}).run(df)
    assert result.passed is True


def test_empty_expected_schema_always_passes(df):
    result = SchemaCheck(expected_schema={}).run(df)
    assert result.passed is True


def test_check_name(df):
    result = SchemaCheck(expected_schema=EXPECTED).run(df)
    assert result.check_name == "schema_check"


def test_default_severity_is_error(df):
    result = SchemaCheck(expected_schema=EXPECTED).run(df)
    assert result.severity == "error"

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

import pandas as pd

from dq_framework.base import BaseDQCheck
from dq_framework.models import DQResult, Severity


@dataclass
class SchemaCheck(BaseDQCheck):
    name: ClassVar[str] = "schema_check"
    expected_schema: dict[str, str]
    severity: Severity = "error"

    def run(self, df: pd.DataFrame) -> DQResult:
        missing_columns = [c for c in self.expected_schema if c not in df.columns]
        extra_columns = [c for c in df.columns if c not in self.expected_schema]

        dtype_mismatches: dict[str, dict[str, str]] = {}
        for col, expected_dtype in self.expected_schema.items():
            if col in df.columns:
                actual_dtype = str(df[col].dtype)
                if actual_dtype != expected_dtype:
                    dtype_mismatches[col] = {"expected": expected_dtype, "actual": actual_dtype}

        passed = not missing_columns and not dtype_mismatches
        message = "Schema check passed" if passed else "Schema violations found"
        return DQResult(
            check_name=self.name,
            passed=passed,
            severity=self.severity,
            message=message,
            metadata={
                "missing_columns": missing_columns,
                "extra_columns": extra_columns,
                "dtype_mismatches": dtype_mismatches,
            },
        )

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

import pandas as pd

from dq_framework.base import BaseDQCheck
from dq_framework.models import DQResult, Severity


@dataclass
class ValueRangeCheck(BaseDQCheck):
    name: ClassVar[str] = "value_range_check"
    column: str
    min_value: float
    max_value: float
    severity: Severity = "error"

    def run(self, df: pd.DataFrame) -> DQResult:
        if self.column not in df.columns:
            return DQResult(
                check_name=self.name,
                passed=False,
                severity=self.severity,
                message=f"Column '{self.column}' not found in DataFrame",
                metadata={"missing_column": self.column},
            )

        series = df[self.column].dropna()
        below_min = int((series < self.min_value).sum())
        above_max = int((series > self.max_value).sum())
        violations = below_min + above_max
        passed = violations == 0
        message = (
            f"All values in '{self.column}' within [{self.min_value}, {self.max_value}]"
            if passed
            else f"{violations} value(s) in '{self.column}' outside [{self.min_value}, {self.max_value}]"
        )
        return DQResult(
            check_name=self.name,
            passed=passed,
            severity=self.severity,
            message=message,
            metadata={
                "column": self.column,
                "min": self.min_value,
                "max": self.max_value,
                "violations": violations,
                "below_min": below_min,
                "above_max": above_max,
            },
        )

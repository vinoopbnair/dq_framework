from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

import pandas as pd

from dq_framework.base import BaseDQCheck
from dq_framework.models import DQResult, Severity


@dataclass
class NullCheck(BaseDQCheck):
    """Fail if any listed column exceeds the null rate threshold."""

    name: ClassVar[str] = "null_check"

    columns: list[str]
    threshold: float = 0.0
    severity: Severity = "error"

    def run(self, df: pd.DataFrame) -> DQResult:
        missing = [c for c in self.columns if c not in df.columns]
        if missing:
            return DQResult(
                check_name=self.name,
                passed=False,
                severity=self.severity,
                message=f"Columns not found in DataFrame: {missing}",
                metadata={"missing_columns": missing},
            )

        violations: dict[str, float] = {}
        for col in self.columns:
            null_rate = float(df[col].isna().mean())
            if null_rate > self.threshold:
                violations[col] = round(null_rate, 4)

        passed = len(violations) == 0
        message = (
            "All null checks passed"
            if passed
            else f"Null threshold ({self.threshold}) exceeded in: {list(violations.keys())}"
        )
        return DQResult(
            check_name=self.name,
            passed=passed,
            severity=self.severity,
            message=message,
            metadata={"violations": violations, "threshold": self.threshold},
        )

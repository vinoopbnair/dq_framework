from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

import pandas as pd

from dq_framework.base import BaseDQCheck
from dq_framework.models import DQResult, Severity


@dataclass
class UniquenessCheck(BaseDQCheck):
    name: ClassVar[str] = "uniqueness_check"
    columns: list[str]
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

        total = len(df)
        unique = df[self.columns].drop_duplicates().shape[0]
        duplicate_count = total - unique
        passed = duplicate_count == 0
        message = (
            "Uniqueness check passed"
            if passed
            else f"{duplicate_count} duplicate row(s) found on columns: {self.columns}"
        )
        return DQResult(
            check_name=self.name,
            passed=passed,
            severity=self.severity,
            message=message,
            metadata={
                "columns": self.columns,
                "total_rows": total,
                "unique_rows": unique,
                "duplicate_count": duplicate_count,
            },
        )

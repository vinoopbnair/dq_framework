from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

import pandas as pd

from dq_framework.base import BaseDQCheck
from dq_framework.models import DQResult, Severity


@dataclass
class RowCountCheck(BaseDQCheck):
    name: ClassVar[str] = "row_count_check"
    min_count: int
    max_count: int
    severity: Severity = "error"

    def run(self, df: pd.DataFrame) -> DQResult:
        count = len(df)
        passed = self.min_count <= count <= self.max_count
        message = (
            f"Row count {count} within [{self.min_count}, {self.max_count}]"
            if passed
            else f"Row count {count} outside expected range [{self.min_count}, {self.max_count}]"
        )
        return DQResult(
            check_name=self.name,
            passed=passed,
            severity=self.severity,
            message=message,
            metadata={"row_count": count, "min": self.min_count, "max": self.max_count},
        )

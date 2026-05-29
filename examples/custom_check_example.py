"""
Extensibility example — Open/Closed Principle in action.

Shows how a third-party team adds a custom DQ check without modifying
any core framework code. Only a subclass + registry.register() is needed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

import pandas as pd

from dq_framework import DQCheckRegistry, DQRunner
from dq_framework.base import BaseDQCheck
from dq_framework.models import DQResult, Severity

# ---------------------------------------------------------------------------
# Custom check — defined entirely outside the framework
# ---------------------------------------------------------------------------

@dataclass
class NoFutureTimestampsCheck(BaseDQCheck):
    """Fail if any value in a datetime column is in the future."""

    name: ClassVar[str] = "no_future_timestamps"

    column: str
    severity: Severity = "warn"

    def run(self, df: pd.DataFrame) -> DQResult:
        if self.column not in df.columns:
            return DQResult(
                check_name=self.name,
                passed=False,
                severity=self.severity,
                message=f"Column '{self.column}' not found",
                metadata={},
            )

        now = pd.Timestamp.now()
        future_mask = pd.to_datetime(df[self.column]) > now
        future_count = int(future_mask.sum())
        passed = future_count == 0

        return DQResult(
            check_name=self.name,
            passed=passed,
            severity=self.severity,
            message=(
                f"{future_count} future timestamp(s) found in '{self.column}'"
                if not passed
                else f"No future timestamps in '{self.column}'"
            ),
            metadata={"column": self.column, "future_count": future_count},
        )


# ---------------------------------------------------------------------------
# Registration — plug the custom check into the shared registry
# ---------------------------------------------------------------------------

registry = DQCheckRegistry()
registry.register(NoFutureTimestampsCheck)

# Decorator form also works:
# @registry.register
# class AnotherCustomCheck(BaseDQCheck): ...

# ---------------------------------------------------------------------------
# Pipeline usage — DQRunner is unaware of the custom check's internals
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    sample_data = pd.DataFrame({
        "event_id": [1, 2, 3],
        "created_at": [
            "2024-01-01",
            "2025-06-01",
            "2099-12-31",  # future — will fail
        ],
    })

    runner = DQRunner(checks=[
        registry.get("no_future_timestamps")(column="created_at", severity="warn"),
    ])

    report = runner.run(sample_data)

    print(f"Overall passed: {report.passed}")
    for result in report.results:
        status = "✅" if result.passed else "❌"
        print(f"  {status} [{result.severity.upper()}] {result.check_name}: {result.message}")
        if result.metadata:
            print(f"     metadata: {result.metadata}")

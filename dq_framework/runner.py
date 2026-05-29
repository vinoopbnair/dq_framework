from __future__ import annotations

import pandas as pd

from dq_framework.base import BaseDQCheck
from dq_framework.models import DQReport


class DQRunner:
    def __init__(self, checks: list[BaseDQCheck]) -> None:
        self._checks = checks

    def run(self, df: pd.DataFrame) -> DQReport:
        results = [check.run(df) for check in self._checks]
        overall = all(r.passed for r in results)
        return DQReport(passed=overall, results=results)

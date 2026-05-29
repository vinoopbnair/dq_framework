from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

import pandas as pd

from dq_framework.models import DQResult


class BaseDQCheck(ABC):
    name: ClassVar[str]

    @abstractmethod
    def run(self, df: pd.DataFrame) -> DQResult:
        ...

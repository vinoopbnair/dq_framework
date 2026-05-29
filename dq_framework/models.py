from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


Severity = Literal["warn", "error"]


@dataclass
class DQResult:
    check_name: str
    passed: bool
    severity: Severity
    message: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class DQReport:
    passed: bool
    results: list[DQResult] = field(default_factory=list)

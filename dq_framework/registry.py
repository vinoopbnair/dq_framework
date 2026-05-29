from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dq_framework.base import BaseDQCheck


class DQCheckRegistry:
    def __init__(self) -> None:
        self._registry: dict[str, type[BaseDQCheck]] = {}

    def register(self, check_cls: type[BaseDQCheck]) -> type[BaseDQCheck]:
        self._registry[check_cls.name] = check_cls
        return check_cls

    def get(self, name: str) -> type[BaseDQCheck]:
        if name not in self._registry:
            raise KeyError(f"No check registered under name '{name}'")
        return self._registry[name]

    def list(self) -> list[str]:
        return list(self._registry.keys())

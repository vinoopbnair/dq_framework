import pandas as pd
import pytest

from dq_framework.base import BaseDQCheck
from dq_framework.models import DQResult
from dq_framework.registry import DQCheckRegistry


class MockCheck(BaseDQCheck):
    name = "mock"

    def run(self, df: pd.DataFrame) -> DQResult:
        return DQResult(self.name, True, "error", "ok", {})


class AnotherCheck(BaseDQCheck):
    name = "another"

    def run(self, df: pd.DataFrame) -> DQResult:
        return DQResult(self.name, True, "warn", "ok", {})


def test_register_and_get():
    registry = DQCheckRegistry()
    registry.register(MockCheck)
    assert registry.get("mock") is MockCheck


def test_get_unknown_raises_key_error():
    registry = DQCheckRegistry()
    with pytest.raises(KeyError, match="unknown"):
        registry.get("unknown")


def test_list_checks():
    registry = DQCheckRegistry()
    registry.register(MockCheck)
    registry.register(AnotherCheck)
    names = registry.list()
    assert "mock" in names
    assert "another" in names
    assert len(names) == 2


def test_register_returns_class():
    registry = DQCheckRegistry()
    result = registry.register(MockCheck)
    assert result is MockCheck


def test_register_as_decorator():
    registry = DQCheckRegistry()

    @registry.register
    class DecoCheck(BaseDQCheck):
        name = "deco"

        def run(self, df: pd.DataFrame) -> DQResult:
            return DQResult(self.name, True, "error", "ok", {})

    assert registry.get("deco") is DecoCheck


def test_overwrite_registration():
    registry = DQCheckRegistry()
    registry.register(MockCheck)

    class MockCheckV2(BaseDQCheck):
        name = "mock"

        def run(self, df: pd.DataFrame) -> DQResult:
            return DQResult(self.name, True, "error", "v2", {})

    registry.register(MockCheckV2)
    assert registry.get("mock") is MockCheckV2

import pandas as pd
import pytest

from dq_framework.base import BaseDQCheck
from dq_framework.models import DQResult


class ConcreteCheck(BaseDQCheck):
    name = "concrete"

    def run(self, df: pd.DataFrame) -> DQResult:
        return DQResult(self.name, True, "error", "ok", {})


def test_base_check_cannot_be_instantiated():
    with pytest.raises(TypeError):
        BaseDQCheck()  # type: ignore[abstract]


def test_concrete_subclass_runs():
    check = ConcreteCheck()
    df = pd.DataFrame({"a": [1, 2, 3]})
    result = check.run(df)
    assert isinstance(result, DQResult)
    assert result.check_name == "concrete"
    assert result.passed is True


def test_concrete_check_has_name():
    check = ConcreteCheck()
    assert check.name == "concrete"


def test_subclass_without_run_cannot_instantiate():
    class IncompleteCheck(BaseDQCheck):
        name = "incomplete"

    with pytest.raises(TypeError):
        IncompleteCheck()  # type: ignore[abstract]

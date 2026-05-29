import pandas as pd
import pytest

from dq_framework.base import BaseDQCheck
from dq_framework.models import DQReport, DQResult
from dq_framework.runner import DQRunner


class PassCheck(BaseDQCheck):
    name = "pass_check"

    def run(self, df: pd.DataFrame) -> DQResult:
        return DQResult(self.name, True, "error", "all good", {})


class FailCheck(BaseDQCheck):
    name = "fail_check"

    def run(self, df: pd.DataFrame) -> DQResult:
        return DQResult(self.name, False, "error", "failed", {"rows": len(df)})


@pytest.fixture
def df() -> pd.DataFrame:
    return pd.DataFrame({"a": [1, 2, 3]})


def test_runner_all_pass(df):
    runner = DQRunner(checks=[PassCheck()])
    report = runner.run(df)
    assert isinstance(report, DQReport)
    assert report.passed is True
    assert len(report.results) == 1
    assert report.results[0].check_name == "pass_check"


def test_runner_one_fail_flips_overall(df):
    runner = DQRunner(checks=[PassCheck(), FailCheck()])
    report = runner.run(df)
    assert report.passed is False
    assert len(report.results) == 2


def test_runner_all_fail(df):
    runner = DQRunner(checks=[FailCheck()])
    report = runner.run(df)
    assert report.passed is False


def test_runner_empty_checks(df):
    runner = DQRunner(checks=[])
    report = runner.run(df)
    assert report.passed is True
    assert report.results == []


def test_runner_preserves_result_order(df):
    runner = DQRunner(checks=[PassCheck(), FailCheck(), PassCheck()])
    report = runner.run(df)
    assert [r.check_name for r in report.results] == ["pass_check", "fail_check", "pass_check"]


def test_runner_passes_dataframe_to_checks():
    received: list[pd.DataFrame] = []

    class CaptureCheck(BaseDQCheck):
        name = "capture"

        def run(self, df: pd.DataFrame) -> DQResult:
            received.append(df)
            return DQResult(self.name, True, "error", "ok", {})

    input_df = pd.DataFrame({"x": [10, 20]})
    DQRunner(checks=[CaptureCheck()]).run(input_df)
    assert len(received) == 1
    assert received[0] is input_df

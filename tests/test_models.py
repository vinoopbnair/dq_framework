from dq_framework.models import DQReport, DQResult


def test_dq_result_fields():
    r = DQResult(check_name="null_check", passed=True, severity="error", message="ok", metadata={})
    assert r.check_name == "null_check"
    assert r.passed is True
    assert r.severity == "error"
    assert r.message == "ok"
    assert r.metadata == {}


def test_dq_result_with_metadata():
    r = DQResult("schema_check", False, "warn", "missing col", {"missing": ["col_a"]})
    assert r.metadata == {"missing": ["col_a"]}


def test_dq_report_all_pass():
    results = [
        DQResult("c1", True, "error", "ok", {}),
        DQResult("c2", True, "warn", "ok", {}),
    ]
    report = DQReport(passed=True, results=results)
    assert report.passed is True
    assert len(report.results) == 2


def test_dq_report_fail():
    results = [DQResult("c1", False, "error", "failed", {})]
    report = DQReport(passed=False, results=results)
    assert report.passed is False


def test_dq_report_empty():
    report = DQReport(passed=True, results=[])
    assert report.results == []

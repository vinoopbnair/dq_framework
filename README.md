# dq-framework

A production-ready Data Quality framework for Python pipelines. Pipelines call `DQRunner.run(df)` after execution and receive a structured `DQReport` they can act on.

- No external DQ dependencies (no Great Expectations, no Soda)
- Composable — run one check or twenty in a single call
- Extensible — add custom checks by subclassing, zero core changes required
- Structured output — every check returns a typed `DQResult` with metadata

---

## Installation

```bash
pip install pandas          # runtime dependency
pip install pytest          # for running tests
```

Clone the repo and install in editable mode:

```bash
git clone <repo-url>
cd dq-framework
pip install -e ".[dev]"
```

---

## Quickstart

```python
import pandas as pd
from dq_framework import DQRunner, NullCheck, UniquenessCheck, RowCountCheck

df = pd.read_parquet("orders.parquet")

runner = DQRunner(checks=[
    NullCheck(columns=["order_id", "amount"], threshold=0.0),
    UniquenessCheck(columns=["order_id"]),
    RowCountCheck(min_count=1, max_count=1_000_000),
])

report = runner.run(df)

if not report.passed:
    for result in report.results:
        if not result.passed:
            print(f"[{result.severity.upper()}] {result.check_name}: {result.message}")
    raise ValueError("DQ checks failed — halting pipeline")
```

---

## Built-in Checks

### NullCheck

Fails if any listed column exceeds the null rate threshold.

```python
NullCheck(
    columns=["user_id", "email"],   # columns to check
    threshold=0.05,                 # allow up to 5% nulls (default: 0.0)
    severity="error",               # "error" | "warn" (default: "error")
)
```

`metadata` keys: `violations` (dict col → null rate), `threshold`

---

### UniquenessCheck

Fails if a column or composite key contains duplicates.

```python
# Single key
UniquenessCheck(columns=["order_id"])

# Composite key
UniquenessCheck(columns=["date", "user_id"])
```

`metadata` keys: `columns`, `total_rows`, `unique_rows`, `duplicate_count`

---

### RowCountCheck

Fails if the row count falls outside `[min_count, max_count]` (inclusive).

```python
RowCountCheck(min_count=1_000, max_count=500_000)
```

`metadata` keys: `row_count`, `min`, `max`

---

### SchemaCheck

Fails if expected columns are missing or have wrong dtypes. Extra columns in the DataFrame are **not** a failure.

```python
SchemaCheck(expected_schema={
    "order_id":   "int64",
    "amount":     "float64",
    "created_at": "str",
})
```

`metadata` keys: `missing_columns`, `extra_columns`, `dtype_mismatches`

> **Tip**: capture dtypes from a reference DataFrame to avoid hardcoding:
> ```python
> schema = {col: str(reference_df[col].dtype) for col in reference_df.columns}
> ```

---

### ValueRangeCheck

Fails if any non-null value in a numeric column falls outside `[min_value, max_value]` (inclusive). NaN values are ignored.

```python
ValueRangeCheck(column="amount", min_value=0.01, max_value=10_000.00, severity="warn")
```

`metadata` keys: `column`, `min`, `max`, `violations`, `below_min`, `above_max`

---

## Pipeline Integration Patterns

### Pattern 1 — Halt on error

```python
report = DQRunner(checks=checks).run(df)

if not report.passed:
    errors = [r for r in report.results if not r.passed and r.severity == "error"]
    if errors:
        raise RuntimeError(f"DQ failed: {[r.check_name for r in errors]}")
```

### Pattern 2 — Warn and continue

```python
report = DQRunner(checks=checks).run(df)

for result in report.results:
    if not result.passed:
        logger.warning("[DQ:%s] %s | metadata=%s",
                       result.severity, result.message, result.metadata)
# pipeline continues regardless
```

### Pattern 3 — Config-driven via registry

Useful when check configuration lives in YAML or a database.

```python
from dq_framework import DQCheckRegistry, NullCheck, RowCountCheck

registry = DQCheckRegistry()
registry.register(NullCheck)
registry.register(RowCountCheck)

# config loaded from YAML / DB
config = [
    {"name": "null_check",     "kwargs": {"columns": ["order_id"], "threshold": 0.0}},
    {"name": "row_count_check","kwargs": {"min_count": 1000, "max_count": 1_000_000}},
]

checks = [registry.get(c["name"])(**c["kwargs"]) for c in config]
report = DQRunner(checks=checks).run(df)
```

---

## Adding Custom Checks

The framework follows the **Open/Closed Principle** — you add checks by
subclassing `BaseDQCheck`. No core files need to change.

### Step 1 — Subclass `BaseDQCheck`

```python
from __future__ import annotations
from dataclasses import dataclass
from typing import ClassVar
import pandas as pd
from dq_framework.base import BaseDQCheck
from dq_framework.models import DQResult, Severity

@dataclass
class NoFutureTimestampsCheck(BaseDQCheck):
    name: ClassVar[str] = "no_future_timestamps"

    column: str
    severity: Severity = "warn"

    def run(self, df: pd.DataFrame) -> DQResult:
        now = pd.Timestamp.now()
        future = int((pd.to_datetime(df[self.column]) > now).sum())
        passed = future == 0
        return DQResult(
            check_name=self.name,
            passed=passed,
            severity=self.severity,
            message=f"{future} future timestamp(s) in '{self.column}'" if not passed
                    else f"No future timestamps in '{self.column}'",
            metadata={"column": self.column, "future_count": future},
        )
```

### Step 2 — Register and use

```python
from dq_framework import DQCheckRegistry, DQRunner

registry = DQCheckRegistry()
registry.register(NoFutureTimestampsCheck)

runner = DQRunner(checks=[
    registry.get("no_future_timestamps")(column="created_at"),
])

report = runner.run(df)
```

The decorator form also works:

```python
@registry.register
class NoFutureTimestampsCheck(BaseDQCheck):
    ...
```

---

## Output Reference

### `DQResult`

| Field        | Type                  | Description                          |
| :----------- | :-------------------- | :----------------------------------- |
| `check_name` | `str`                 | Registered name of the check         |
| `passed`     | `bool`                | Whether the check passed             |
| `severity`   | `"warn"` \| `"error"` | Impact level set by the caller       |
| `message`    | `str`                 | Human-readable summary               |
| `metadata`   | `dict[str, Any]`      | Check-specific diagnostic detail     |

### `DQReport`

| Field     | Type              | Description                              |
| :-------- | :---------------- | :--------------------------------------- |
| `passed`  | `bool`            | `True` only if all checks passed         |
| `results` | `list[DQResult]`  | One entry per check, in execution order  |

---

## Running Tests

```bash
pytest tests/ -v
```

Expected output: **79 passed** (21 unit + 48 check + 10 integration).

---

## Project Structure

```
dq_framework/
├── models.py              # DQResult, DQReport
├── base.py                # BaseDQCheck ABC
├── registry.py            # DQCheckRegistry
├── runner.py              # DQRunner
└── checks/
    ├── null_check.py
    ├── uniqueness_check.py
    ├── row_count_check.py
    ├── schema_check.py
    └── value_range_check.py

tests/
├── test_models.py
├── test_base.py
├── test_registry.py
├── test_runner.py
├── test_null_check.py
├── test_uniqueness_check.py
├── test_row_count_check.py
├── test_schema_check.py
├── test_value_range_check.py
└── test_integration.py

examples/
└── custom_check_example.py

sample_pipeline.py
```

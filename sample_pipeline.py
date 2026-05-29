"""
Sample pipeline — end-to-end demonstration of dq-framework.

Shows two integration patterns:
  1. Halt on error  — pipeline stops if any ERROR-severity check fails
  2. Warn and continue — pipeline logs warnings but proceeds
"""

from __future__ import annotations

import json
import sys
import uuid

import pandas as pd
import psycopg2
from sqlalchemy import create_engine

from dq_framework import (
    DQCheckRegistry,
    DQRunner,
    NullCheck,
    RowCountCheck,
    SchemaCheck,
    UniquenessCheck,
    ValueRangeCheck,
)


DB_URL = "postgresql://localhost/postgres"
ENGINE = create_engine(DB_URL)


# ---------------------------------------------------------------------------
# Postgres writer
# ---------------------------------------------------------------------------

def write_results_to_postgres(pipeline_name: str, report) -> None:
    run_id = str(uuid.uuid4())
    rows = [
        (
            run_id,
            pipeline_name,
            r.check_name,
            r.passed,
            r.severity,
            r.message,
            json.dumps(r.metadata),
        )
        for r in report.results
    ]
    with psycopg2.connect(DB_URL) as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO dq_results
                    (run_id, pipeline_name, check_name, passed, severity, message, metadata)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                rows,
            )


# ---------------------------------------------------------------------------
# Simulated data sources
# ---------------------------------------------------------------------------

def load_clean_orders() -> pd.DataFrame:
    return pd.DataFrame({
        "order_id":   [1001, 1002, 1003, 1004, 1005],
        "customer_id":[  10,   20,   30,   40,   50],
        "amount":     [29.99, 149.00, 9.99, 75.50, 200.00],
        "status":     ["paid", "paid", "pending", "paid", "refunded"],
    })


def load_dirty_orders() -> pd.DataFrame:
    return pd.DataFrame({
        "order_id":   [1001, 1001, 1003, None, 1005],   # duplicate + null
        "customer_id":[  10,   20,   30,   40,   50],
        "amount":     [29.99, -5.00, 9.99, 75.50, 99999.00],  # negatives + outlier
        "status":     ["paid", "paid", "pending", "paid", "refunded"],
    })


# ---------------------------------------------------------------------------
# DQ check suite
# ---------------------------------------------------------------------------

def build_checks(reference_df: pd.DataFrame) -> list:
    return [
        NullCheck(
            columns=["order_id", "customer_id", "amount"],
            threshold=0.0,
            severity="error",
        ),
        UniquenessCheck(
            columns=["order_id"],
            severity="error",
        ),
        RowCountCheck(
            min_count=1,
            max_count=1_000_000,
            severity="error",
        ),
        SchemaCheck(
            expected_schema={col: str(reference_df[col].dtype) for col in reference_df.columns},
            severity="error",
        ),
        ValueRangeCheck(
            column="amount",
            min_value=0.01,
            max_value=10_000.00,
            severity="warn",   # flag outliers but don't block
        ),
    ]


# ---------------------------------------------------------------------------
# Pipeline helper
# ---------------------------------------------------------------------------

def run_pipeline(name: str, df: pd.DataFrame, checks: list, halt_on_error: bool) -> bool:
    print(f"\n{'='*60}")
    print(f"Pipeline: {name}")
    print(f"Rows: {len(df)}  |  halt_on_error={halt_on_error}")
    print("=" * 60)

    report = DQRunner(checks=checks).run(df)
    write_results_to_postgres(name, report)

    for result in report.results:
        icon = "✅" if result.passed else ("❌" if result.severity == "error" else "⚠️ ")
        print(f"  {icon} [{result.severity.upper():5}] {result.check_name}: {result.message}")

    print(f"\nOverall: {'PASSED ✅' if report.passed else 'FAILED ❌'}")

    if report.passed:
        df.to_sql("orders", ENGINE, if_exists="append", index=False)
        print(f"  → {len(df)} row(s) written to orders table.")

    if not report.passed and halt_on_error:
        error_failures = [r for r in report.results if not r.passed and r.severity == "error"]
        if error_failures:
            print(f"Halting pipeline — {len(error_failures)} error-severity check(s) failed.")
            return False

    return True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    reference = load_clean_orders()
    checks = build_checks(reference)

    # Pattern 1 — clean data, halt on error
    success = run_pipeline(
        name="orders_clean  (halt-on-error)",
        df=load_clean_orders(),
        checks=checks,
        halt_on_error=True,
    )
    print(f"→ Pipeline proceeded: {success}")

    # Pattern 2 — dirty data, halt on error
    success = run_pipeline(
        name="orders_dirty  (halt-on-error)",
        df=load_dirty_orders(),
        checks=checks,
        halt_on_error=True,
    )
    print(f"→ Pipeline proceeded: {success}")

    # Pattern 3 — dirty data, warn and continue
    success = run_pipeline(
        name="orders_dirty  (warn-and-continue)",
        df=load_dirty_orders(),
        checks=checks,
        halt_on_error=False,
    )
    print(f"→ Pipeline proceeded: {success}")

    # Pattern 4 — registry-driven (config-driven check discovery)
    print(f"\n{'='*60}")
    print("Pattern 4: registry-driven check discovery")
    print("=" * 60)
    registry = DQCheckRegistry()
    for cls in [NullCheck, UniquenessCheck, RowCountCheck, SchemaCheck, ValueRangeCheck]:
        registry.register(cls)

    config = [
        {"name": "null_check",    "kwargs": {"columns": ["order_id"], "threshold": 0.0}},
        {"name": "row_count_check","kwargs": {"min_count": 1, "max_count": 1_000_000}},
    ]
    driven_checks = [registry.get(c["name"])(**c["kwargs"]) for c in config]
    report = DQRunner(checks=driven_checks).run(load_clean_orders())
    print(f"  Config-driven report passed: {report.passed}")

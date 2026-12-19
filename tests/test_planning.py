"""Tests for specification intake and dependency planning."""

import pytest

from aeo.planning import PlanningError, RetryPolicy, ingest_specification, topological_order


def payload():
    return {
        "id": "spec-1",
        "title": "Sample delivery",
        "objective": "Deliver a tested feature",
        "constraints": ["No production changes"],
        "acceptance_criteria": [
            {"id": "AC-1", "description": "Tests pass", "verification": "pytest exits zero"}
        ],
        "tasks": [
            {
                "id": "T-2",
                "title": "Implement",
                "description": "Implement feature",
                "depends_on": ["T-1"],
                "acceptance_criteria": ["AC-1"],
            },
            {"id": "T-1", "title": "Design", "description": "Write design"},
        ],
    }


def test_ingest_specification_preserves_traceability():
    spec = ingest_specification(payload())
    assert spec.id == "spec-1"
    assert spec.tasks[0].acceptance_criteria == ("AC-1",)
    assert topological_order(spec) == ("T-1", "T-2")


def test_rejects_missing_acceptance_criteria():
    data = payload()
    data["acceptance_criteria"] = []
    with pytest.raises(PlanningError, match="At least one acceptance criterion"):
        ingest_specification(data)


def test_rejects_unknown_dependency():
    data = payload()
    data["tasks"][0]["depends_on"] = ["missing"]
    with pytest.raises(PlanningError, match="unknown task"):
        ingest_specification(data)


def test_rejects_dependency_cycle():
    data = payload()
    data["tasks"][1]["depends_on"] = ["T-2"]
    with pytest.raises(PlanningError, match="cycle"):
        ingest_specification(data)


def test_rejects_duplicate_task_ids():
    data = payload()
    data["tasks"][1]["id"] = "T-2"
    with pytest.raises(PlanningError, match="Duplicate task id"):
        ingest_specification(data)


def test_retry_policy_is_bounded():
    assert RetryPolicy(max_attempts=3, max_elapsed_seconds=900).max_attempts == 3
    with pytest.raises(PlanningError):
        RetryPolicy(max_attempts=6)
    with pytest.raises(PlanningError):
        RetryPolicy(max_elapsed_seconds=86401)

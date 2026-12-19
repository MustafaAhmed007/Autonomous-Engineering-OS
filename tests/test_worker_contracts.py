import pytest

from aeo.workers.contracts import WorkerCapabilities, WorkerHealth


def test_worker_capabilities_serialize_as_provider_neutral_contract() -> None:
    capabilities = WorkerCapabilities(
        provider="antigravity",
        version="1.5.9",
        modes=("plan", "accept-edits"),
        output_formats=("json", "text"),
        supports_sandbox=True,
        reports_usage=True,
    )

    assert capabilities.to_dict() == {
        "provider": "antigravity",
        "version": "1.5.9",
        "modes": ("plan", "accept-edits"),
        "output_formats": ("json", "text"),
        "supports_sandbox": True,
        "supports_cancellation": False,
        "reports_usage": True,
    }


@pytest.mark.parametrize("provider", ["", " "])
def test_worker_capabilities_reject_empty_provider(provider: str) -> None:
    with pytest.raises(ValueError, match="provider must not be empty"):
        WorkerCapabilities(provider=provider)


def test_worker_capabilities_reject_empty_capability_values() -> None:
    with pytest.raises(ValueError, match="must not contain empty values"):
        WorkerCapabilities(provider="example", modes=("plan", " "))


def test_worker_health_serializes_ready_state() -> None:
    health = WorkerHealth(
        provider="antigravity",
        status="ready",
        checked_at="2026-12-19T12:00:00+00:00",
        executable="C:/tools/agy.exe",
        version="1.5.9",
        detail="Executable and version probe succeeded.",
    )

    assert health.to_dict()["status"] == "ready"
    assert health.to_dict()["executable"] == "C:/tools/agy.exe"


def test_worker_health_rejects_unknown_state() -> None:
    with pytest.raises(ValueError, match="Unsupported worker health status"):
        WorkerHealth(provider="example", status="healthy", checked_at="now")


def test_worker_health_requires_timestamp_and_bounds_detail() -> None:
    with pytest.raises(ValueError, match="checked_at must not be empty"):
        WorkerHealth(provider="example", status="unknown", checked_at=" ")

    with pytest.raises(ValueError, match="detail exceeds"):
        WorkerHealth(
            provider="example",
            status="unknown",
            checked_at="now",
            detail="x" * 2_001,
        )

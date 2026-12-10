"""Intentional failure used to demonstrate TestPulse's report pipeline."""


def test_seeded_assertion_failure() -> None:
    assert "workspace-ready" == "workspace-pending", "seeded demo assertion"

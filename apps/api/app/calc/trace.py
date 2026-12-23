"""Helpers for formula trace serialization."""

from app.calc.base import FormulaTrace


def traces_to_dicts(traces: list[FormulaTrace]) -> list[dict]:
    return [t.to_dict() for t in traces]

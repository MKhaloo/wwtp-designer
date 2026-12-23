from app.calc.base import DesignAdapter
from app.calc.network.adapter import NetworkGravityAdapter
from app.calc.reference_catalog import get_adapter_reference
from app.calc.standards.dwa_a131 import DwaA131Adapter
from app.calc.standards.metcalf_eddy import MetcalfEddyAdapter
from app.calc.standards.qasim import QasimAdapter

_ADAPTERS: dict[str, DesignAdapter] = {
    DwaA131Adapter.standard_id: DwaA131Adapter(),
    MetcalfEddyAdapter.standard_id: MetcalfEddyAdapter(),
    QasimAdapter.standard_id: QasimAdapter(),
    NetworkGravityAdapter.standard_id: NetworkGravityAdapter(),
}


def list_standards() -> list[dict]:
    return [
        {
            "id": a.standard_id,
            "name_fa": a.name_fa,
            "name_en": a.name_en,
            "maturity": a.maturity,
            "reference": get_adapter_reference(a.standard_id),
        }
        for a in _ADAPTERS.values()
    ]


def get_adapter(standard_id: str) -> DesignAdapter:
    if standard_id not in _ADAPTERS:
        raise KeyError(f"Unknown standard: {standard_id}")
    return _ADAPTERS[standard_id]

"""DWA-A 131 path — unit-by-unit ASP design orchestrator."""

from app.calc.base import DesignAdapter, DesignInput, DesignResult
from app.calc.standards.dwa_a131.units import run_asp_train


class DwaA131Adapter(DesignAdapter):
    standard_id = "dwa_a131"
    name_fa = "ATV/DWA — DWA-A 131"
    name_en = "ATV/DWA — DWA-A 131"
    maturity = "partial"

    def run(self, data: DesignInput) -> DesignResult:
        return run_asp_train(data)

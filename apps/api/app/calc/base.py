from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class DesignInput:
    """Enriched project-level design boundary conditions."""

    capacity_m3_d: float
    bod_mg_l: float
    cod_mg_l: float
    tss_mg_l: float
    tn_mg_l: float
    tp_mg_l: float
    temperature_c: float
    effluent_bod_mg_l: float
    effluent_tss_mg_l: float
    peak_factor: float = 2.0
    q_min_factor: float = 0.4
    temperature_summer_c: float | None = None
    temperature_winter_c: float | None = None
    elevation_m: float = 0.0
    vss_mg_l: float | None = None
    nh4_mg_l: float | None = None
    alkalinity_mg_l: float | None = None
    effluent_tn_mg_l: float | None = None
    effluent_tp_mg_l: float | None = None
    effluent_nh4_mg_l: float | None = None
    unit_params: dict[str, dict[str, Any]] = field(default_factory=dict)

    @property
    def q_avg(self) -> float:
        return self.capacity_m3_d

    @property
    def q_peak(self) -> float:
        return self.capacity_m3_d * self.peak_factor

    @property
    def q_min(self) -> float:
        return self.capacity_m3_d * self.q_min_factor

    @property
    def t_design(self) -> float:
        if self.temperature_winter_c is not None:
            return self.temperature_winter_c
        return self.temperature_c


@dataclass
class FormulaTrace:
    formula_id: str
    name: str
    equation: str
    reference: str
    edition: str
    assumptions: str
    units_in: dict[str, str]
    units_out: dict[str, str]
    inputs: dict[str, Any]
    outputs: dict[str, Any]
    status: str = "ok"
    unit_type: str | None = None
    validation_example: str | None = None
    reference_id: str | None = None
    reference_locator: str | None = None
    method_kind: str = "engineering_calculation"
    implementation_status: str = "partial"

    def to_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


@dataclass
class UnitDesignResult:
    unit_type: str
    label_fa: str
    params_used: dict[str, Any]
    results: dict[str, Any]
    qto_drivers: dict[str, float]
    traces: list[FormulaTrace] = field(default_factory=list)
    stream_out: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "label_fa": self.label_fa,
            **self.results,
            "params_used": self.params_used,
            "qto_drivers": self.qto_drivers,
            "stream_out": self.stream_out,
        }


@dataclass
class DesignResult:
    standard_id: str
    status: str
    message: str
    unit_results: dict[str, dict[str, Any]] = field(default_factory=dict)
    traces: list[FormulaTrace] = field(default_factory=list)
    mass_balance: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "standard_id": self.standard_id,
            "status": self.status,
            "message": self.message,
            "unit_results": self.unit_results,
            "traces": [t.to_dict() for t in self.traces],
            "mass_balance": self.mass_balance,
        }


class DesignAdapter(ABC):
    standard_id: str
    name_fa: str
    name_en: str
    maturity: str  # ready | partial | placeholder

    @abstractmethod
    def run(self, data: DesignInput) -> DesignResult:
        raise NotImplementedError

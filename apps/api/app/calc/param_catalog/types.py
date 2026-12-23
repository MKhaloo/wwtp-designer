from typing import Any, Literal

from pydantic import BaseModel, Field


class ParamField(BaseModel):
    key: str
    label_fa: str
    label_en: str
    unit: str = ""
    dtype: Literal["number", "integer", "string", "boolean", "enum"] = "number"
    group: Literal["hydraulic", "process", "geometry", "equipment", "site"] = "process"
    default: Any = None
    min: float | None = None
    max: float | None = None
    options: list[str] | None = None
    description_fa: str = ""
    editable: bool = True


class OutputField(BaseModel):
    key: str
    label_fa: str
    label_en: str
    unit: str = ""
    group: Literal["hydraulic", "process", "geometry", "equipment", "qto"] = "geometry"


class FormulaGuide(BaseModel):
    name_fa: str
    equation: str
    meaning_fa: str
    variables_fa: str = ""


class UnitGuide(BaseModel):
    summary_fa: str = ""
    purpose_fa: str = ""
    how_it_works_fa: str = ""
    when_to_use_fa: str = ""
    standards_note_fa: str = ""
    tips_fa: list[str] = Field(default_factory=list)
    safety_fa: list[str] = Field(default_factory=list)
    formulas: list[FormulaGuide] = Field(default_factory=list)


class UnitSchema(BaseModel):
    standard_id: str
    unit_type: str
    label_fa: str
    label_en: str
    maturity: Literal["ready", "partial", "placeholder"] = "partial"
    inputs: list[ParamField] = Field(default_factory=list)
    outputs: list[OutputField] = Field(default_factory=list)
    guide: UnitGuide = Field(default_factory=UnitGuide)

    def default_params(self) -> dict[str, Any]:
        return {f.key: f.default for f in self.inputs if f.default is not None}

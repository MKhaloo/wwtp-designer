# Domain Model

Canonical: [DOMAIN_MODEL.md](DOMAIN_MODEL.md)

Entities: `User`, `Organization`, `Project`, `ProjectVersion` (with `standard_id`), `InfluentSpec`, `EffluentLimits`, `SiteConditions`, `Flowsheet`, `FlowNode`, `FlowEdge`, `UnitTypeCatalog`, `DesignRun`, `FormulaTrace`, `QuantityItem`, `BoqLine`, `PriceBookItem`, `ReportArtifact`.

Key relations: Project → Versions → Flowsheet & DesignRuns → Traces / QTO / BOQ.

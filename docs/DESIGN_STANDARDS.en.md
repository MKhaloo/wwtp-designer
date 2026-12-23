# Design Standards & References

Canonical: [DESIGN_STANDARDS.md](DESIGN_STANDARDS.md)

| ID | Reference | v0.1 status |
| --- | --- | --- |
| `dwa_a131` | ATV/DWA (esp. DWA-A 131) | Executable documented stub |
| `metcalf_eddy` | Metcalf & Eddy | Registered placeholder |
| `qasim` | Qasim — Wastewater Treatment Plants | Registered placeholder |

Shared `DesignAdapter` contract: influent/effluent/site in → unit dimensions + `FormulaTrace` out.

Delivery order for real solvers: DWA → Metcalf & Eddy → Qasim.  
Engineering acceptance: reproduce at least one reference numerical example per completed formula.

# API Contract (v0.1)

OpenAPI from FastAPI is the runtime source of truth. Summary:

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Liveness |
| POST | `/api/auth/login` | JWT login (stub users) |
| GET | `/api/standards` | List design standards |
| GET/POST | `/api/projects` | List / create projects |
| GET/PATCH | `/api/projects/{id}` | Get / update project |
| GET/PUT | `/api/projects/{id}/flowsheet` | Get / save flowsheet |
| POST | `/api/projects/{id}/design-runs` | Run design for selected standard |
| GET | `/api/projects/{id}/design-runs/latest` | Latest design result |
| POST | `/api/projects/{id}/qto` | Build QTO from latest design |
| POST | `/api/projects/{id}/estimate` | Map QTO to price book |
| GET | `/api/projects/{id}/reports/pdf` | Calculation booklet PDF |
| GET | `/api/projects/{id}/reports/excel` | Cost workbook Excel |

Auth: `Authorization: Bearer <token>` on protected routes (dev may allow open access with default engineer user).

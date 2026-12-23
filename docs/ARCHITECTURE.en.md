# Technical Architecture — WWTP Designer

Canonical: [ARCHITECTURE.md](ARCHITECTURE.md)

## Stack

React 18+ / TypeScript / Vite / TanStack Query / RTL UI / `@xyflow/react`  
FastAPI / SQLAlchemy 2 / Alembic / Pydantic v2 / JWT  
PostgreSQL 16 · ReportLab · openpyxl · Docker Compose

## Modules

`auth`, `projects`, `flowsheet`, `design` (with `standard_id`), `calc`, `qto`, `estimate`, `reports`

## Calc engine

`apps/api/app/calc/` with adapters `dwa_a131`, `metcalf_eddy`, `qasim` and formula traces. No hard dependency on WaterTAP/QSDsan.

## Deploy

Compose for online/dev; same images offline on Windows with dedicated port (18080 suggested).

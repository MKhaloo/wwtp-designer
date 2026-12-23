# Product Requirements Document — WWTP Designer

**Canonical product language:** Persian ([PRD.md](PRD.md))  
**Doc version:** 0.1

## Summary

WWTP Designer is a web platform for wastewater treatment plant process design, flowsheet editing, quantity takeoff, cost estimating, and engineering documentation—from project intake to calculation booklet and cost reports.

## Problem

Consultants today split process design, QTO, and estimating across disconnected tools; formula provenance is weak and dimensional changes do not cascade into costs.

## Goals

1. Traceable design against ATV/DWA, Metcalf & Eddy, and Qasim
2. Process-unit flowsheet editing (GPS-X-like layout interaction)
3. Link design dimensions to QTO/BOQ
4. Online and offline (Windows LAN) deployment
5. Generic QTO/BOQ core for future non-WWTP assets

## Personas

Consultant process engineer, estimator, utility owner, system admin.

## Functional epics

Project intake → process flowsheet → multi-standard design → parametric units → QTO → estimate → PDF/Excel deliverables.

## Out of scope for v0.1

Full structural design, definitive rebar, shop drawings, advanced dynamic simulation, full BIM/IFC, production SSO.

## Non-functionals

Persian RTL UI; formula traceability; owned calc engine; dedicated offline port (e.g. 18080); project versioning.

## v0.1 success

One sample municipal ASP plant: intake → flowsheet → DWA-path design → preliminary QTO/estimate → PDF/Excel with citations.

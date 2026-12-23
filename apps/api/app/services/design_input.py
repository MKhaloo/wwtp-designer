from app.calc.base import DesignInput
from app.calc.standards.dwa_a131.units.orchestrator import default_unit_params
from app.models import Project


def project_to_design_input(project: Project) -> DesignInput:
    defaults = default_unit_params() if project.standard_id == "dwa_a131" else {}
    merged = {**defaults, **(project.unit_params or {})}
    # deep-merge per unit
    for unit, vals in (project.unit_params or {}).items():
        base = defaults.get(unit, {})
        merged[unit] = {**base, **(vals or {})}
    return DesignInput(
        capacity_m3_d=project.capacity_m3_d,
        bod_mg_l=project.bod_mg_l,
        cod_mg_l=project.cod_mg_l,
        tss_mg_l=project.tss_mg_l,
        tn_mg_l=project.tn_mg_l,
        tp_mg_l=project.tp_mg_l,
        temperature_c=project.temperature_c,
        effluent_bod_mg_l=project.effluent_bod_mg_l,
        effluent_tss_mg_l=project.effluent_tss_mg_l,
        peak_factor=getattr(project, "peak_factor", 2.0) or 2.0,
        q_min_factor=getattr(project, "q_min_factor", 0.4) or 0.4,
        temperature_summer_c=getattr(project, "temperature_summer_c", None),
        temperature_winter_c=getattr(project, "temperature_winter_c", None),
        elevation_m=getattr(project, "elevation_m", 0.0) or 0.0,
        vss_mg_l=getattr(project, "vss_mg_l", None),
        nh4_mg_l=getattr(project, "nh4_mg_l", None),
        alkalinity_mg_l=getattr(project, "alkalinity_mg_l", None),
        effluent_tn_mg_l=getattr(project, "effluent_tn_mg_l", None),
        effluent_tp_mg_l=getattr(project, "effluent_tp_mg_l", None),
        effluent_nh4_mg_l=getattr(project, "effluent_nh4_mg_l", None),
        unit_params=merged,
    )

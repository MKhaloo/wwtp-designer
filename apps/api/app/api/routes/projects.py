import hashlib
import json
from copy import deepcopy
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.engineering_validation import validate_graph, validate_unit_params
from app.calc.param_catalog import get_unit_schema
from app.calc.network.graph_design import run_network_graph
from app.calc.registry import get_adapter
from app.core.database import get_db
from app.models import BoqLine, DesignRun, Flowsheet, NetworkGraph, Project, ProjectMember, QuantityItem
from app.schemas import (
    BoqLineOut,
    DesignRunOut,
    FlowsheetIn,
    FlowsheetOut,
    NetworkIn,
    NetworkOut,
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
    QuantityItemOut,
    UnitParamsUpdate,
)
from app.services.audit import audit
from app.services.design_input import project_to_design_input
from app.services.estimate import map_qto_to_boq
from app.services.flowsheet_templates import ASP_MUNICIPAL_TEMPLATE
from app.services.network_templates import NETWORK_TRUNK_TEMPLATE
from app.services.qto import build_quantity_items
from app.services.reports import build_excel, build_pdf

router = APIRouter(prefix="/projects", tags=["projects"])

RUN_KIND = Literal["plant", "network"]
NULLABLE_PROJECT_FIELDS = {
    "temperature_summer_c",
    "temperature_winter_c",
    "vss_mg_l",
    "nh4_mg_l",
    "alkalinity_mg_l",
    "effluent_tn_mg_l",
    "effluent_tp_mg_l",
    "effluent_nh4_mg_l",
}


def _get_project(db: Session, project_id: int, user: dict, *, write: bool = False) -> Project:
    query = db.query(Project).filter(Project.id == project_id)
    if write:
        query = query.with_for_update()
    project = query.one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="پروژه یافت نشد")

    if user.get("role") == "admin" or user.get("is_dev"):
        return project

    user_id = user.get("id")
    membership = None
    if user_id is not None:
        membership = db.query(ProjectMember).filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        ).one_or_none()
    owns_project = user_id is not None and project.owner_id == user_id
    if not owns_project and membership is None:
        # Do not reveal the existence of projects outside the caller's scope.
        raise HTTPException(status_code=404, detail="پروژه یافت نشد")

    if write and (user.get("role") == "viewer" or (membership and membership.role == "viewer")):
        raise HTTPException(status_code=403, detail="دسترسی ویرایش این پروژه برای شما فعال نیست")
    return project


def _project_snapshot(project: Project) -> dict:
    return {name: deepcopy(getattr(project, name)) for name in ProjectCreate.model_fields}


def _graph_snapshot(
    graph,
    warnings: list[str],
    *,
    include_node_params: bool = False,
) -> dict:
    nodes = deepcopy(list(graph.nodes or []))
    # Node data is enriched with calculated outputs after a run. Those fields
    # are not engine inputs and must not make an identical rerun hash differ.
    for node in nodes:
        data = dict(node.get("data") or {})
        for computed_key in ("design", "qto_drivers", "needs_recalc"):
            data.pop(computed_key, None)
        if not include_node_params:
            data.pop("params", None)
        node["data"] = data
    return {
        "nodes": nodes,
        "edges": deepcopy(list(graph.edges or [])),
        "viewport": deepcopy(dict(graph.viewport or {})),
        "updated_at": graph.updated_at.isoformat() if graph.updated_at else None,
        "validation_warnings": warnings,
    }


def _input_hash(run_kind: str, standard_id: str, inputs: dict, graph: dict) -> str:
    graph_inputs = {key: graph[key] for key in ("nodes", "edges", "viewport", "validation_warnings")}
    canonical = json.dumps(
        {"run_kind": run_kind, "standard_id": standard_id, "inputs": inputs, "graph": graph_inputs},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _latest_run(db: Session, project_id: int, kind: str | None = None) -> DesignRun | None:
    query = db.query(DesignRun).filter(DesignRun.project_id == project_id)
    project = db.get(Project, project_id)
    if project and project.run_floor_id is not None:
        query = query.filter(DesignRun.id > project.run_floor_id)
    if kind == "network":
        query = query.filter(or_(DesignRun.run_kind == "network", DesignRun.standard_id == "network_gravity"))
    elif kind == "plant":
        query = query.filter(DesignRun.standard_id != "network_gravity")
    return query.order_by(DesignRun.id.desc()).first()


def _resolve_run(
    db: Session,
    project_id: int,
    *,
    design_run_id: int | None = None,
    kind: str | None = None,
) -> DesignRun:
    run = db.get(DesignRun, design_run_id) if design_run_id is not None else _latest_run(db, project_id, kind)
    if not run or run.project_id != project_id:
        raise HTTPException(status_code=404, detail="اجرای طراحی موردنظر موجود نیست")
    return run


def _validation_standard(project_standard: str, unit_type: str) -> str:
    if get_unit_schema(project_standard, unit_type) is not None:
        return project_standard
    if get_unit_schema("network_gravity", unit_type) is not None:
        return "network_gravity"
    return project_standard


@router.get("", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db), _user=Depends(get_current_user)) -> list[Project]:
    query = db.query(Project)
    if _user.get("role") != "admin" and not _user.get("is_dev"):
        user_id = _user.get("id")
        if user_id is None:
            return []
        member_project_ids = db.query(ProjectMember.project_id).filter(ProjectMember.user_id == user_id)
        query = query.filter(or_(Project.owner_id == user_id, Project.id.in_(member_project_ids)))
    return query.order_by(Project.updated_at.desc(), Project.id.desc()).all()


@router.post("", response_model=ProjectOut)
def create_project(
    body: ProjectCreate,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
) -> Project:
    if _user.get("role") == "viewer":
        raise HTTPException(status_code=403, detail="نقش مشاهده‌گر امکان ایجاد پروژه ندارد")
    values = body.model_dump()
    values["owner_id"] = _user.get("id")
    if values["unit_params"]:
        values["unit_params"] = {
            unit_type: validate_unit_params(_validation_standard(body.standard_id, unit_type), unit_type, params)
            for unit_type, params in values["unit_params"].items()
        }
    project = Project(**values)
    db.add(project)
    db.flush()
    fs = Flowsheet(
        project_id=project.id,
        nodes=ASP_MUNICIPAL_TEMPLATE["nodes"],
        edges=ASP_MUNICIPAL_TEMPLATE["edges"],
        viewport=ASP_MUNICIPAL_TEMPLATE["viewport"],
    )
    db.add(fs)
    net = NetworkGraph(
        project_id=project.id,
        nodes=NETWORK_TRUNK_TEMPLATE["nodes"],
        edges=NETWORK_TRUNK_TEMPLATE["edges"],
        viewport=NETWORK_TRUNK_TEMPLATE["viewport"],
    )
    db.add(net)
    audit(db, _user, "project.created", project.id)
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db), _user=Depends(get_current_user)) -> Project:
    return _get_project(db, project_id, _user)


@router.get("/{project_id}/permissions")
def project_permissions(
    project_id: int,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
) -> dict:
    project = _get_project(db, project_id, _user)
    if _user.get("role") == "admin" or _user.get("is_dev"):
        access_role = "admin"
    elif _user.get("role") == "viewer":
        access_role = "viewer"
    elif project.owner_id == _user.get("id"):
        access_role = "owner"
    else:
        member = db.query(ProjectMember).filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == _user.get("id"),
        ).one_or_none()
        access_role = member.role if member else "viewer"
    return {"project_id": project_id, "role": access_role, "can_edit": access_role in ("admin", "owner", "editor")}


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    body: ProjectUpdate,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
) -> Project:
    project = _get_project(db, project_id, _user, write=True)
    patch = body.model_dump(exclude_unset=True)
    invalid_nulls = sorted(key for key, value in patch.items() if value is None and key not in NULLABLE_PROJECT_FIELDS)
    if invalid_nulls:
        raise HTTPException(status_code=422, detail=f"فیلد اجباری نمی‌تواند خالی باشد: {', '.join(invalid_nulls)}")

    candidate = _project_snapshot(project)
    candidate.update(patch)
    # Revalidate cross-field relationships (for example COD >= BOD and
    # effluent targets <= influent) after applying a partial update.
    validated = ProjectCreate.model_validate(candidate).model_dump()
    if "unit_params" in patch:
        standard_id = validated["standard_id"]
        validated_params: dict[str, dict] = {}
        for unit_type, params in validated["unit_params"].items():
            validation_standard = _validation_standard(standard_id, unit_type)
            validated_params[unit_type] = validate_unit_params(validation_standard, unit_type, params)
        validated["unit_params"] = validated_params
    for key in patch:
        setattr(project, key, validated[key])
    audit(db, _user, "project.basis_updated", project.id, fields=sorted(patch))
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}/flowsheet", response_model=FlowsheetOut)
def get_flowsheet(project_id: int, db: Session = Depends(get_db), _user=Depends(get_current_user)) -> FlowsheetOut:
    project = _get_project(db, project_id, _user)
    fs = project.flowsheet
    if not fs:
        raise HTTPException(status_code=404, detail="فلو شیت وجود ندارد")
    return FlowsheetOut(
        project_id=project.id,
        nodes=fs.nodes or [],
        edges=fs.edges or [],
        viewport=fs.viewport or {},
        updated_at=fs.updated_at,
    )


@router.put("/{project_id}/flowsheet", response_model=FlowsheetOut)
def save_flowsheet(
    project_id: int,
    body: FlowsheetIn,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
) -> FlowsheetOut:
    project = _get_project(db, project_id, _user, write=True)
    fs = project.flowsheet
    if not fs:
        fs = Flowsheet(project_id=project.id)
        db.add(fs)
    fs.nodes = body.nodes
    fs.edges = body.edges
    fs.viewport = body.viewport
    audit(db, _user, "project.flowsheet_saved", project.id)
    db.commit()
    db.refresh(fs)
    return FlowsheetOut(
        project_id=project.id,
        nodes=fs.nodes,
        edges=fs.edges,
        viewport=fs.viewport,
        updated_at=fs.updated_at,
    )


def _ensure_network(db: Session, project: Project) -> NetworkGraph:
    net = project.network
    if not net:
        net = NetworkGraph(
            project_id=project.id,
            nodes=NETWORK_TRUNK_TEMPLATE["nodes"],
            edges=NETWORK_TRUNK_TEMPLATE["edges"],
            viewport=NETWORK_TRUNK_TEMPLATE["viewport"],
        )
        db.add(net)
        db.flush()
    return net


@router.get("/{project_id}/network", response_model=NetworkOut)
def get_network(project_id: int, db: Session = Depends(get_db), _user=Depends(get_current_user)) -> NetworkOut:
    project = _get_project(db, project_id, _user)
    net = _ensure_network(db, project)
    db.commit()
    return NetworkOut(
        project_id=project.id,
        nodes=net.nodes or [],
        edges=net.edges or [],
        viewport=net.viewport or {},
        updated_at=net.updated_at,
    )


@router.put("/{project_id}/network", response_model=NetworkOut)
def save_network(
    project_id: int,
    body: NetworkIn,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
) -> NetworkOut:
    project = _get_project(db, project_id, _user, write=True)
    net = _ensure_network(db, project)
    net.nodes = body.nodes
    net.edges = body.edges
    net.viewport = body.viewport
    audit(db, _user, "project.network_saved", project.id)
    db.commit()
    db.refresh(net)
    return NetworkOut(
        project_id=project.id,
        nodes=net.nodes,
        edges=net.edges,
        viewport=net.viewport,
        updated_at=net.updated_at,
    )


def _apply_results_to_graph(
    nodes: list,
    unit_results: dict,
    node_results: dict | None = None,
) -> list:
    updated = deepcopy(list(nodes or []))
    node_results = node_results or {}
    for node in updated:
        node_id = str(node.get("id") or "")
        data = dict(node.get("data") or {})
        unit_type = data.get("unitType")
        node_result = node_results.get(node_id)
        ur = node_result or unit_results.get(unit_type)
        if ur:
            data["design"] = ur
            # Network node parameters are explicit user inputs. Do not replace
            # sparse overrides with generated defaults after a run, otherwise
            # an identical second run would have a different input hash.
            if node_result is None:
                data["params"] = ur.get("params_used") or data.get("params")
            data["qto_drivers"] = ur.get("qto_drivers") or {}
            data["needs_recalc"] = False
            node["data"] = data
    return updated


@router.post("/{project_id}/network/design-runs", response_model=DesignRunOut)
def run_network_design(
    project_id: int, db: Session = Depends(get_db), _user=Depends(get_current_user)
) -> DesignRun:
    project = _get_project(db, project_id, _user, write=True)
    net = _ensure_network(db, project)
    network_nodes = list(net.nodes or [])
    network_edges = list(net.edges or [])
    warnings = validate_graph(network_nodes, network_edges, "network_gravity")
    for node in network_nodes:
        node_data = node.get("data") or {}
        unit_type = str(node_data.get("unitType") or "")
        node_params = node_data.get("params") or {}
        if node_params:
            validate_unit_params("network_gravity", unit_type, node_params)
    inputs = _project_snapshot(project)
    graph = _graph_snapshot(net, warnings, include_node_params=True)
    result = run_network_graph(project_to_design_input(project), network_nodes, network_edges)
    message = result.message
    if warnings:
        message += " | هشدار گراف: " + "؛ ".join(warnings)
    run = DesignRun(
        project_id=project.id,
        standard_id=result.standard_id,
        run_kind="network",
        status=result.status,
        message=message,
        input_snapshot=inputs,
        graph_snapshot=graph,
        input_hash=_input_hash("network", result.standard_id, inputs, graph),
        unit_results=result.unit_results,
        traces=[t.to_dict() for t in result.traces],
        mass_balance=result.mass_balance,
    )
    db.add(run)
    if result.unit_results:
        net.nodes = _apply_results_to_graph(
            network_nodes,
            result.unit_results,
            (result.mass_balance or {}).get("node_results"),
        )
    db.flush()
    audit(db, _user, "design.network_run", project.id, run_id=run.id, status=run.status)
    db.commit()
    db.refresh(run)
    return run


@router.post("/{project_id}/design-runs", response_model=DesignRunOut)
def run_design(project_id: int, db: Session = Depends(get_db), _user=Depends(get_current_user)) -> DesignRun:
    project = _get_project(db, project_id, _user, write=True)
    if not project.flowsheet:
        raise HTTPException(status_code=422, detail="فلوشیت پروژه موجود نیست")
    warnings = validate_graph(
        list(project.flowsheet.nodes or []),
        list(project.flowsheet.edges or []),
        project.standard_id,
    )
    inputs = _project_snapshot(project)
    graph = _graph_snapshot(project.flowsheet, warnings)
    try:
        adapter = get_adapter(project.standard_id)
    except KeyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    result = adapter.run(project_to_design_input(project))
    message = result.message
    if warnings:
        message += " | هشدار گراف: " + "؛ ".join(warnings)
    run = DesignRun(
        project_id=project.id,
        standard_id=result.standard_id,
        run_kind="plant",
        status=result.status,
        message=message,
        input_snapshot=inputs,
        graph_snapshot=graph,
        input_hash=_input_hash("plant", result.standard_id, inputs, graph),
        unit_results=result.unit_results,
        traces=[t.to_dict() for t in result.traces],
        mass_balance=result.mass_balance,
    )
    db.add(run)

    # Merge design dims + params onto flowsheet node data
    if project.flowsheet and result.unit_results:
        project.flowsheet.nodes = _apply_results_to_graph(
            list(project.flowsheet.nodes or []), result.unit_results
        )

    db.flush()
    audit(db, _user, "design.plant_run", project.id, run_id=run.id, status=run.status)
    db.commit()
    db.refresh(run)
    return run


@router.put("/{project_id}/unit-params/{unit_type}", response_model=ProjectOut)
def update_unit_params(
    project_id: int,
    unit_type: str,
    body: UnitParamsUpdate,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
) -> Project:
    project = _get_project(db, project_id, _user, write=True)
    if body.unit_type is not None and body.unit_type != unit_type:
        raise HTTPException(status_code=422, detail="نوع واحد در مسیر و بدنه باید یکسان باشد")
    validation_standard = _validation_standard(project.standard_id, unit_type)
    clean_params = validate_unit_params(validation_standard, unit_type, body.params)

    if body.node_id:
        target_graph = None
        target_nodes = None
        for candidate in (project.network, project.flowsheet):
            if candidate is None:
                continue
            candidate_nodes = deepcopy(list(candidate.nodes or []))
            if any(str(node.get("id") or "") == body.node_id for node in candidate_nodes):
                target_graph = candidate
                target_nodes = candidate_nodes
                break
        if target_graph is None or target_nodes is None:
            raise HTTPException(status_code=404, detail="گره موردنظر در گراف پروژه یافت نشد")
        matched = False
        for node in target_nodes:
            if str(node.get("id") or "") != body.node_id:
                continue
            data = dict(node.get("data") or {})
            if data.get("unitType") != unit_type:
                raise HTTPException(status_code=422, detail="نوع واحد انتخاب‌شده با گره مقصد یکسان نیست")
            merged_node_params = dict(data.get("params") or {})
            merged_node_params.update(clean_params)
            data["params"] = validate_unit_params(validation_standard, unit_type, merged_node_params)
            data["needs_recalc"] = True
            node["data"] = data
            matched = True
            break
        if not matched:
            raise HTTPException(status_code=404, detail="گره موردنظر در گراف پروژه یافت نشد")
        target_graph.nodes = target_nodes
        audit(
            db,
            _user,
            "project.node_params_updated",
            project.id,
            unit_type=unit_type,
            node_id=body.node_id,
        )
        db.commit()
        db.refresh(project)
        return project

    current = dict(project.unit_params or {})
    merged = dict(current.get(unit_type) or {})
    merged.update(clean_params)
    # Validate the entire persisted payload, not just the patch.
    merged = validate_unit_params(validation_standard, unit_type, merged)
    current[unit_type] = merged
    project.unit_params = current

    for graph in (project.flowsheet, project.network):
        if graph is None:
            continue
        nodes = deepcopy(list(graph.nodes or []))
        for node in nodes:
            if (node.get("data") or {}).get("unitType") == unit_type:
                data = dict(node.get("data") or {})
                data["params"] = merged
                data["needs_recalc"] = True
                node["data"] = data
        graph.nodes = nodes

    audit(db, _user, "project.unit_params_updated", project.id, unit_type=unit_type)
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}/design-runs/latest", response_model=DesignRunOut)
def latest_design(
    project_id: int,
    kind: RUN_KIND = "plant",
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
) -> DesignRun:
    _get_project(db, project_id, _user)
    run = _latest_run(db, project_id, kind)
    if not run:
        raise HTTPException(status_code=404, detail="اجرای طراحی موجود نیست")
    return run


@router.post("/{project_id}/qto", response_model=list[QuantityItemOut])
def build_qto(
    project_id: int,
    kind: RUN_KIND | None = None,
    design_run_id: int | None = None,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
) -> list[QuantityItem]:
    project = _get_project(db, project_id, _user, write=True)
    try:
        run = _resolve_run(db, project_id, design_run_id=design_run_id, kind=kind)
    except HTTPException as exc:
        raise HTTPException(status_code=400, detail="ابتدا طراحی متناظر را اجرا کنید") from exc
    db.query(QuantityItem).filter(QuantityItem.design_run_id == run.id).delete()
    items = []
    for raw in build_quantity_items(run):
        item = QuantityItem(project_id=project.id, design_run_id=run.id, **raw)
        db.add(item)
        items.append(item)
    audit(db, _user, "design.qto_generated", project.id, run_id=run.id)
    db.commit()
    for item in items:
        db.refresh(item)
    return items


@router.post("/{project_id}/estimate", response_model=list[BoqLineOut])
def build_estimate(
    project_id: int,
    kind: RUN_KIND | None = None,
    design_run_id: int | None = None,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
) -> list[BoqLine]:
    project = _get_project(db, project_id, _user, write=True)
    if design_run_id is None and kind is None:
        latest_item = (
            db.query(QuantityItem)
            .filter(QuantityItem.project_id == project_id, QuantityItem.design_run_id.is_not(None))
            .order_by(QuantityItem.id.desc())
            .first()
        )
        design_run_id = latest_item.design_run_id if latest_item else None
    try:
        run = _resolve_run(db, project_id, design_run_id=design_run_id, kind=kind)
    except HTTPException as exc:
        raise HTTPException(status_code=400, detail="ابتدا طراحی و متره متناظر را اجرا کنید") from exc
    qto = db.query(QuantityItem).filter(QuantityItem.design_run_id == run.id).all()
    if not qto:
        raise HTTPException(status_code=400, detail="ابتدا متره را اجرا کنید")
    db.query(BoqLine).filter(BoqLine.design_run_id == run.id).delete()
    lines = []
    for raw in map_qto_to_boq(qto):
        line = BoqLine(project_id=project.id, design_run_id=run.id, **raw)
        db.add(line)
        lines.append(line)
    audit(db, _user, "design.estimate_generated", project.id, run_id=run.id)
    db.commit()
    for line in lines:
        db.refresh(line)
    return lines


@router.get("/{project_id}/reports/pdf")
def report_pdf(
    project_id: int,
    kind: RUN_KIND = "plant",
    design_run_id: int | None = None,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
) -> Response:
    project = _get_project(db, project_id, _user)
    run = _resolve_run(db, project_id, design_run_id=design_run_id, kind=kind)
    boq = db.query(BoqLine).filter(BoqLine.design_run_id == run.id).all()
    pdf = build_pdf(project, run, boq)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="project_{project_id}.pdf"'},
    )


@router.get("/{project_id}/reports/excel")
def report_excel(
    project_id: int,
    kind: RUN_KIND = "plant",
    design_run_id: int | None = None,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
) -> Response:
    project = _get_project(db, project_id, _user)
    run = _resolve_run(db, project_id, design_run_id=design_run_id, kind=kind)
    boq = db.query(BoqLine).filter(BoqLine.design_run_id == run.id).all()
    xlsx = build_excel(
        project,
        boq,
        traces=run.traces,
        unit_results=run.unit_results,
        mass_balance=run.mass_balance,
    )
    return Response(
        content=xlsx,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="project_{project_id}.xlsx"'},
    )

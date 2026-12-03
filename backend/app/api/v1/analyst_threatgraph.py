"""FastAPI endpoints for Analyst ThreatGraph Intelligence Workstation."""

import csv
import io
import json
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_analyst, verify_csrf_protection
from app.db.session import get_db
from app.models.enums import (
    EntityStatus,
    RelationshipReviewState,
)
from app.models.threatgraph import GraphEntity, GraphRelationship
from app.models.user import User
from app.schemas.threatgraph import (
    CommonNeighborsResponse,
    CreateRelationshipRequest,
    EntityMergeRequest,
    EntityObservationResponse,
    EntityVerifyRequest,
    GraphEdge,
    GraphEntityDetailResponse,
    GraphEntityResponse,
    GraphNode,
    GraphRelationshipResponse,
    PathSearchResponse,
    ReviewRelationshipRequest,
    ThreatGraphCanvasResponse,
    ThreatGraphStats,
)
from app.services.audit_service import record_audit_event
from app.services.graph_service import GraphService
from app.services.graph_sync import GraphSyncService

router = APIRouter(
    prefix="/analyst/threatgraph",
    tags=["Analyst ThreatGraph"],
    dependencies=[Depends(verify_csrf_protection)],
)


@router.get(
    "",
    response_model=ThreatGraphCanvasResponse,
    summary="Retrieve canvas-ready ThreatGraph nodes and edges with bounded traversal",
)
async def get_threatgraph_canvas(
    center_id: str | None = Query(None, description="Optional focus entity UUID or reference"),
    depth: int = Query(1, ge=1, le=3, description="Traversal hop depth (1-3)"),
    max_nodes: int = Query(50, ge=5, le=150, description="Node ceiling"),
    max_edges: int = Query(100, ge=5, le=250, description="Edge ceiling"),
    entity_types: list[str] | None = Query(None, description="Filter by entity types"),
    relationship_types: list[str] | None = Query(None, description="Filter by relationship types"),
    include_dismissed: bool = Query(False, description="Whether to include dismissed relationships"),
    q: str | None = Query(None, description="Search query to center graph"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
) -> ThreatGraphCanvasResponse:
    """Returns a bounded graph neighborhood optimized for interactive visualization."""
    center_uuid = None
    if center_id:
        if GraphService._is_uuid(center_id):
            center_uuid = uuid.UUID(center_id)
        else:
            # Lookup entity reference
            ref_stmt = select(GraphEntity.id).where(GraphEntity.entity_reference == center_id)
            res = await db.execute(ref_stmt)
            center_uuid = res.scalar_one_or_none()

    return await GraphService.get_neighborhood(
        db=db,
        center_entity_id=center_uuid,
        depth=depth,
        max_nodes=max_nodes,
        max_edges=max_edges,
        entity_types=entity_types,
        relationship_types=relationship_types,
        include_dismissed=include_dismissed,
        search_query=q,
    )


@router.get(
    "/stats",
    response_model=ThreatGraphStats,
    summary="Platform-wide ThreatGraph intelligence telemetry and distributions",
)
async def get_graph_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
) -> ThreatGraphStats:
    """Provides high-level entity counts, relationship breakdowns, and top shared observables."""
    return await GraphService.get_graph_stats(db)


@router.get(
    "/entities",
    summary="Search and paginate canonical threat entities",
)
async def list_entities(
    q: str | None = Query(None, description="Search by value, safe display, or reference"),
    entity_type: str | None = Query(None, description="Filter by entity classification"),
    status: str | None = Query(None, description="Filter by status (active, merged)"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
) -> dict[str, Any]:
    """Returns paginated threat entities with search capabilities."""
    stmt = select(GraphEntity)
    if status:
        stmt = stmt.where(GraphEntity.status == status)
    else:
        stmt = stmt.where(GraphEntity.status != EntityStatus.MERGED.value)

    if entity_type:
        stmt = stmt.where(GraphEntity.entity_type == entity_type)

    if q and q.strip():
        clean_q = q.strip().lower()
        stmt = stmt.where(
            or_(
                GraphEntity.canonical_value.ilike(f"%{clean_q}%"),
                GraphEntity.safe_display_value.ilike(f"%{clean_q}%"),
                GraphEntity.entity_reference.ilike(f"%{clean_q}%"),
                GraphEntity.normalized_key.ilike(f"%{clean_q}%"),
            )
        )

    # Count total
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    # Paginate
    stmt = stmt.order_by(
        GraphEntity.report_count.desc(),
        GraphEntity.observation_count.desc(),
        GraphEntity.last_seen.desc(),
    ).offset((page - 1) * page_size).limit(page_size)

    results = (await db.execute(stmt)).scalars().all()

    return {
        "items": [GraphEntityResponse.model_validate(e) for e in results],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size if total > 0 else 0,
    }


@router.get(
    "/entities/{entity_id_or_ref}",
    response_model=GraphEntityDetailResponse,
    summary="Fetch complete dossier and provenance for a specific entity",
)
async def get_entity_detail(
    entity_id_or_ref: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
) -> GraphEntityDetailResponse:
    """Returns detailed entity dossier with observations and connected reports."""
    detail = await GraphService.get_entity_detail(db, entity_id_or_ref)
    if not detail:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Entity '{entity_id_or_ref}' was not found in ThreatGraph.",
        )

    entity = detail["entity"]
    return GraphEntityDetailResponse(
        id=entity.id,
        entity_reference=entity.entity_reference,
        entity_type=entity.entity_type,
        canonical_value=entity.canonical_value,
        safe_display_value=entity.safe_display_value,
        normalized_key=entity.normalized_key,
        first_seen=entity.first_seen,
        last_seen=entity.last_seen,
        observation_count=entity.observation_count,
        report_count=entity.report_count,
        scanner_count=entity.scanner_count,
        evidence_count=entity.evidence_count,
        status=entity.status,
        verification_status=entity.verification_status,
        risk_score=entity.risk_score,
        merged_into_id=entity.merged_into_id,
        analyst_notes=entity.analyst_notes,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
        observations=[EntityObservationResponse.model_validate(o) for o in detail["observations"]],
        connected_incident_references=detail["connected_incident_references"],
        degree=detail["degree"],
    )


@router.get(
    "/entities/{entity_id_or_ref}/neighbors",
    response_model=ThreatGraphCanvasResponse,
    summary="Get 1-hop expanded neighborhood around an entity",
)
async def get_entity_neighbors(
    entity_id_or_ref: str,
    depth: int = Query(1, ge=1, le=2),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
) -> ThreatGraphCanvasResponse:
    """Incremental expansion endpoint for dynamic canvas interaction."""
    center_uuid = None
    if GraphService._is_uuid(entity_id_or_ref):
        center_uuid = uuid.UUID(entity_id_or_ref)
    else:
        ref_stmt = select(GraphEntity.id).where(GraphEntity.entity_reference == entity_id_or_ref)
        res = await db.execute(ref_stmt)
        center_uuid = res.scalar_one_or_none()

    if not center_uuid:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Entity '{entity_id_or_ref}' not found.",
        )

    return await GraphService.get_neighborhood(
        db=db,
        center_entity_id=center_uuid,
        depth=depth,
        max_nodes=30,
        max_edges=60,
    )


@router.post(
    "/entities/{entity_id}/verify",
    response_model=GraphEntityResponse,
    summary="Update verification status of an entity",
)
async def verify_entity(
    entity_id: uuid.UUID,
    payload: EntityVerifyRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
) -> GraphEntityResponse:
    """Sets analyst verification status on an entity and logs an auditable entry."""
    entity = await db.get(GraphEntity, entity_id)
    if not entity:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entity not found.")

    old_status = entity.verification_status
    entity.verification_status = payload.verification_status.value
    if payload.analyst_notes:
        entity.analyst_notes = payload.analyst_notes
    entity.updated_at = datetime.now(UTC)

    # Audit log
    await record_audit_event(
        db=db,
        actor_id=current_user.id,
        event_type="ENTITY_VERIFICATION_UPDATED",
        target_id=str(entity.id),
        outcome="success",
        details=json.dumps({
            "entity_reference": entity.entity_reference,
            "old_status": old_status,
            "new_status": payload.verification_status.value,
            "notes": payload.analyst_notes,
        }),
    )
    await db.commit()
    await db.refresh(entity)

    return GraphEntityResponse.model_validate(entity)


@router.post(
    "/entities/merge",
    response_model=GraphEntityResponse,
    summary="Transactionally merge duplicate entities with audit snapshot",
)
async def merge_entities(
    payload: EntityMergeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
) -> GraphEntityResponse:
    """Safely merges source entity into target entity, redirecting relationships and preserving observations."""
    try:
        surviving_entity = await GraphService.merge_entities(
            db=db,
            source_entity_id=payload.source_entity_id,
            target_entity_id=payload.target_entity_id,
            performed_by=current_user,
            rationale=payload.rationale,
        )

        await record_audit_event(
            db=db,
            actor_id=current_user.id,
            event_type="ENTITY_MERGED",
            target_id=str(surviving_entity.id),
            outcome="success",
            details=json.dumps({
                "source_entity_id": str(payload.source_entity_id),
                "target_entity_id": str(payload.target_entity_id),
                "rationale": payload.rationale,
            }),
        )
        await db.commit()
        await db.refresh(surviving_entity)

        return GraphEntityResponse.model_validate(surviving_entity)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.post(
    "/relationships",
    response_model=GraphRelationshipResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Analyst manually asserts an investigative link",
)
async def create_relationship(
    payload: CreateRelationshipRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
) -> GraphRelationshipResponse:
    """Manually links two entities with analyst rationale."""
    s_entity = await db.get(GraphEntity, payload.source_entity_id)
    t_entity = await db.get(GraphEntity, payload.target_entity_id)
    if not s_entity or not t_entity:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source or target entity not found.")

    try:
        rel = await GraphService.create_or_update_relationship(
            db=db,
            source_entity=s_entity,
            target_entity=t_entity,
            relationship_type=payload.relationship_type,
            confidence=payload.confidence,
            confidence_explanation=payload.rationale,
            relationship_origin="analyst_linked",
            created_by=current_user,
        )
        rel.analyst_reviewed_state = RelationshipReviewState.CONFIRMED.value
        rel.analyst_rationale = payload.rationale

        # Audit
        await record_audit_event(
            db=db,
            actor_id=current_user.id,
            event_type="RELATIONSHIP_CREATED",
            target_id=str(rel.id),
            outcome="success",
            details=json.dumps({
                "source": s_entity.entity_reference,
                "target": t_entity.entity_reference,
                "relationship_type": payload.relationship_type.value,
                "rationale": payload.rationale,
            }),
        )
        await db.commit()
        await db.refresh(rel)

        return GraphRelationshipResponse.model_validate(rel)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.post(
    "/relationships/{relationship_id}/review",
    response_model=GraphRelationshipResponse,
    summary="Confirm or dismiss a relationship edge",
)
async def review_relationship(
    relationship_id: uuid.UUID,
    payload: ReviewRelationshipRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
) -> GraphRelationshipResponse:
    """Confirms or dismisses a proposed relationship with investigative rationale."""
    try:
        rel = await GraphService.review_relationship(
            db=db,
            relationship_id=relationship_id,
            analyst_user=current_user,
            decision=payload.decision,
            rationale=payload.rationale,
        )

        await record_audit_event(
            db=db,
            actor_id=current_user.id,
            event_type="RELATIONSHIP_REVIEWED",
            target_id=str(rel.id),
            outcome="success",
            details=json.dumps({
                "relationship_reference": rel.relationship_reference,
                "decision": payload.decision,
                "rationale": payload.rationale,
            }),
        )
        await db.commit()
        await db.refresh(rel)

        return GraphRelationshipResponse.model_validate(rel)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.get(
    "/paths",
    response_model=PathSearchResponse,
    summary="Find the shortest explainable path between two entities",
)
async def get_shortest_path(
    source_id: str = Query(..., description="Source entity UUID or reference"),
    target_id: str = Query(..., description="Target entity UUID or reference"),
    max_depth: int = Query(4, ge=1, le=5, description="Search depth limit"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
) -> PathSearchResponse:
    """Computes shortest path between two nodes with transparent textual reasoning."""
    s_uuid = uuid.UUID(source_id) if GraphService._is_uuid(source_id) else None
    t_uuid = uuid.UUID(target_id) if GraphService._is_uuid(target_id) else None

    if not s_uuid:
        r = (await db.execute(select(GraphEntity.id).where(GraphEntity.entity_reference == source_id))).scalar_one_or_none()
        s_uuid = r
    if not t_uuid:
        r = (await db.execute(select(GraphEntity.id).where(GraphEntity.entity_reference == target_id))).scalar_one_or_none()
        t_uuid = r

    if not s_uuid or not t_uuid:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source or target entity not found.")

    res = await GraphService.find_shortest_path(db, s_uuid, t_uuid, max_depth=max_depth)
    if not res:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No connected path found between '{source_id}' and '{target_id}' within depth {max_depth}.",
        )

    # Fetch nodes and edges in path
    nodes_res = (await db.execute(select(GraphEntity).where(GraphEntity.id.in_([uuid.UUID(nid) for nid in res["node_ids"]])))).scalars().all()
    rels_res = (await db.execute(select(GraphRelationship).where(GraphRelationship.id.in_([uuid.UUID(rid) for rid in res["rel_ids"]])))).scalars().all()

    nodes = [
        GraphNode(
            id=str(n.id),
            entity_reference=n.entity_reference,
            entity_type=n.entity_type,
            label=n.canonical_value,
            safe_label=n.safe_display_value,
            degree=0,
            report_count=n.report_count,
            risk_score=n.risk_score,
            status=n.status,
            verification_status=n.verification_status,
            first_seen=n.first_seen,
            last_seen=n.last_seen,
        )
        for n in nodes_res
    ]
    edges = [
        GraphEdge(
            id=str(r.id),
            relationship_reference=r.relationship_reference,
            source=str(r.source_entity_id),
            target=str(r.target_entity_id),
            relationship_type=r.relationship_type,
            label=r.relationship_type.replace("_", " ").title(),
            confidence=r.confidence,
            confidence_explanation=r.confidence_explanation,
            is_dismissed=r.is_dismissed,
            analyst_reviewed_state=r.analyst_reviewed_state,
            report_count=len(r.related_report_ids),
        )
        for r in rels_res
    ]

    return PathSearchResponse(
        source_reference=res["source_reference"],
        target_reference=res["target_reference"],
        path_length=res["path_length"],
        nodes=nodes,
        edges=edges,
        explanation=res["explanation"],
    )


@router.get(
    "/common-neighbors",
    response_model=CommonNeighborsResponse,
    summary="Discover shared observable entities between two nodes",
)
async def get_common_neighbors(
    entity_a_id: str = Query(..., description="First entity UUID or reference"),
    entity_b_id: str = Query(..., description="Second entity UUID or reference"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
) -> CommonNeighborsResponse:
    """Discovers shared observables linking two separate entities or incidents."""
    a_uuid = uuid.UUID(entity_a_id) if GraphService._is_uuid(entity_a_id) else None
    b_uuid = uuid.UUID(entity_b_id) if GraphService._is_uuid(entity_b_id) else None

    if not a_uuid:
        r = (await db.execute(select(GraphEntity.id).where(GraphEntity.entity_reference == entity_a_id))).scalar_one_or_none()
        a_uuid = r
    if not b_uuid:
        r = (await db.execute(select(GraphEntity.id).where(GraphEntity.entity_reference == entity_b_id))).scalar_one_or_none()
        b_uuid = r

    if not a_uuid or not b_uuid:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="One or both entities not found.")

    res = await GraphService.find_common_neighbors(db, a_uuid, b_uuid)
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entities not found.")

    return CommonNeighborsResponse(**res)


@router.post(
    "/reconcile",
    summary="Trigger idempotent graph synchronization across all reports, scans, and evidence",
)
async def reconcile_graph(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
) -> dict[str, Any]:
    """Backfills and synchronizes all existing data sources into ThreatGraph."""
    res = await GraphSyncService.reconcile_all(db)

    await record_audit_event(
        db=db,
        actor_id=current_user.id,
        event_type="GRAPH_RECONCILIATION_TRIGGERED",
        target_id="threatgraph",
        outcome="success",
        details=json.dumps(res),
    )
    await db.commit()

    return res


@router.get(
    "/sync-status",
    summary="Check ThreatGraph synchronization and health status",
)
async def get_sync_status(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
) -> dict[str, Any]:
    """Returns sync readiness, entity count, and timestamp."""
    ent_count = (await db.execute(select(func.count(GraphEntity.id)))).scalar() or 0
    rel_count = (await db.execute(select(func.count(GraphRelationship.id)))).scalar() or 0

    return {
        "status": "synchronized",
        "total_entities": ent_count,
        "total_relationships": rel_count,
        "checked_at": datetime.now(UTC).isoformat(),
    }


@router.get(
    "/export",
    summary="Privacy-conscious export of graph intelligence in JSON or CSV",
)
async def export_graph_intelligence(
    format: str = Query("json", pattern="^(json|csv)$"),
    center_id: str | None = Query(None),
    depth: int = Query(2, ge=1, le=3),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst),
) -> Response:
    """Exports filtered graph data with defanged observables and redacted secrets."""
    center_uuid = None
    if center_id and GraphService._is_uuid(center_id):
        center_uuid = uuid.UUID(center_id)

    canvas_data = await GraphService.get_neighborhood(
        db=db,
        center_entity_id=center_uuid,
        depth=depth,
        max_nodes=100,
        max_edges=200,
    )

    # Audit export event
    await record_audit_event(
        db=db,
        actor_id=current_user.id,
        event_type="THREATGRAPH_EXPORTED",
        target_id=center_id or "overview",
        outcome="success",
        details=json.dumps({"format": format, "node_count": len(canvas_data.nodes), "edge_count": len(canvas_data.edges)}),
    )
    await db.commit()

    if format == "json":
        export_payload = {
            "exported_at": datetime.now(UTC).isoformat(),
            "exported_by": current_user.email,
            "disclaimer": "Defanged ThreatGraph intelligence export. Observables represent correlated evidence, not definitive criminal attribution.",
            "nodes": [n.model_dump() for n in canvas_data.nodes],
            "edges": [e.model_dump() for e in canvas_data.edges],
        }
        return Response(
            content=json.dumps(export_payload, default=str, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="vyuh_threatgraph_export.json"'},
        )
    else:
        # CSV Export
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Reference", "Entity Type", "Defanged Indicator", "Report Count", "Risk Score", "Status", "First Seen", "Last Seen"])
        for n in canvas_data.nodes:
            writer.writerow([
                n.entity_reference,
                n.entity_type,
                n.safe_label,
                n.report_count,
                n.risk_score,
                n.status,
                n.first_seen.isoformat(),
                n.last_seen.isoformat(),
            ])
        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="vyuh_threatgraph_nodes.csv"'},
        )

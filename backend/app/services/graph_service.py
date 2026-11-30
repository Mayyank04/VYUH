"""Graph Query Engine, Entity Resolution, and Link Analysis Service for VYUH ThreatGraph."""

import uuid
from collections import deque
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import (
    EntityStatus,
    EntityType,
    EntityVerificationStatus,
    GraphRelationshipType,
    ObservationSourceType,
    RelationshipOrigin,
    RelationshipReviewState,
)
from app.models.threatgraph import (
    EntityMergeHistory,
    EntityObservation,
    GraphEntity,
    GraphRelationship,
)
from app.models.user import User
from app.schemas.threatgraph import (
    GraphEdge,
    GraphNode,
    ThreatGraphCanvasResponse,
    ThreatGraphStats,
)
from app.services.entity_normalization import (
    EntityNormalizer,
    EntityReferenceGenerator,
    NormalizedEntityResult,
)


def _ensure_utc(dt: datetime | None) -> datetime:
    """Ensures datetime is timezone-aware in UTC to prevent offset comparison errors."""
    if dt is None:
        return datetime.now(UTC)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


class GraphService:
    """Core service for ThreatGraph operations, link analysis, and entity resolution."""

    @classmethod
    async def get_or_create_entity(
        cls,
        db: AsyncSession,
        entity_type: str | EntityType,
        raw_value: str,
        context: dict[str, Any] | None = None,
        source_time: datetime | None = None,
    ) -> GraphEntity | None:
        """Resolves or creates a canonical GraphEntity using deterministic normalization."""
        norm_res: NormalizedEntityResult | None = EntityNormalizer.normalize(
            entity_type=entity_type, raw_value=raw_value, context=context
        )
        if not norm_res:
            return None

        type_str = norm_res.entity_type.value
        norm_key = norm_res.normalized_key
        obs_time = _ensure_utc(source_time)

        # 1. Lookup existing entity by (entity_type, normalized_key)
        stmt = sa.select(GraphEntity).where(
            GraphEntity.entity_type == type_str,
            GraphEntity.normalized_key == norm_key,
        )
        result = await db.execute(stmt)
        entity = result.scalar_one_or_none()

        if entity:
            # If previously merged, resolve to canonical target
            if entity.status == EntityStatus.MERGED.value and entity.merged_into_id:
                target_stmt = sa.select(GraphEntity).where(GraphEntity.id == entity.merged_into_id)
                target_res = await db.execute(target_stmt)
                target_entity = target_res.scalar_one_or_none()
                if target_entity:
                    entity = target_entity

            # Update observation metadata
            if obs_time > _ensure_utc(entity.last_seen):
                entity.last_seen = obs_time
            if obs_time < _ensure_utc(entity.first_seen):
                entity.first_seen = obs_time
            return entity

        # 2. Create new canonical entity
        entity_ref = EntityReferenceGenerator.generate_entity_reference(obs_time.year)
        entity = GraphEntity(
            id=uuid.uuid4(),
            entity_reference=entity_ref,
            entity_type=type_str,
            canonical_value=norm_res.canonical_value,
            safe_display_value=norm_res.safe_display_value,
            normalized_key=norm_key,
            first_seen=obs_time,
            last_seen=obs_time,
            observation_count=0,
            report_count=0,
            scanner_count=0,
            evidence_count=0,
            status=EntityStatus.ACTIVE.value,
            verification_status=EntityVerificationStatus.AUTOMATED_EXTRACTION.value,
            risk_score=0,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        db.add(entity)
        await db.flush()
        return entity

    @classmethod
    async def record_observation(
        cls,
        db: AsyncSession,
        entity: GraphEntity,
        source_type: str | ObservationSourceType,
        source_record_id: str,
        source_field: str,
        extracted_context: str | None = None,
        extraction_method: str = "deterministic",
        extraction_confidence: str = "medium",
        confidence_explanation: str | None = None,
        report_id: uuid.UUID | None = None,
        scan_id: uuid.UUID | None = None,
        evidence_id: uuid.UUID | None = None,
        observation_time: datetime | None = None,
    ) -> EntityObservation:
        """Records an auditable provenance observation linking an entity to a source record."""
        obs_time = _ensure_utc(observation_time)
        source_type_str = source_type.value if isinstance(source_type, ObservationSourceType) else str(source_type)

        observation = EntityObservation(
            id=uuid.uuid4(),
            entity_id=entity.id,
            source_type=source_type_str,
            source_record_id=str(source_record_id),
            report_id=report_id,
            scan_id=scan_id,
            evidence_id=evidence_id,
            source_field=source_field,
            extracted_context=extracted_context[:512] if extracted_context else None,
            extraction_method=extraction_method,
            extraction_confidence=extraction_confidence,
            confidence_explanation=confidence_explanation,
            observation_time=obs_time,
            analyst_review_status="unreviewed",
            created_at=datetime.now(UTC),
        )
        db.add(observation)

        # Update entity counters
        entity.observation_count += 1
        if report_id:
            entity.report_count += 1
        if scan_id:
            entity.scanner_count += 1
        if evidence_id:
            entity.evidence_count += 1

        if obs_time > _ensure_utc(entity.last_seen):
            entity.last_seen = obs_time
        if obs_time < _ensure_utc(entity.first_seen):
            entity.first_seen = obs_time

        await db.flush()
        return observation

    @classmethod
    async def create_or_update_relationship(
        cls,
        db: AsyncSession,
        source_entity: GraphEntity,
        target_entity: GraphEntity,
        relationship_type: str | GraphRelationshipType,
        confidence: str = "medium",
        confidence_explanation: str = "",
        relationship_origin: str = RelationshipOrigin.DETERMINISTIC_EXTRACTION.value,
        directionality: str = "directed",
        source_observation_id: str | None = None,
        report_id: str | None = None,
        evidence_id: str | None = None,
        created_by: User | None = None,
        observation_time: datetime | None = None,
    ) -> GraphRelationship:
        """Creates or strengthens a directed or bidirectional edge between two entities."""
        rel_type_str = (
            relationship_type.value
            if isinstance(relationship_type, GraphRelationshipType)
            else str(relationship_type)
        )
        obs_time = _ensure_utc(observation_time)

        # Prevent redundant self-loops
        if source_entity.id == target_entity.id:
            raise ValueError("Self-loop relationships are not permitted in ThreatGraph.")

        stmt = sa.select(GraphRelationship).where(
            GraphRelationship.source_entity_id == source_entity.id,
            GraphRelationship.target_entity_id == target_entity.id,
            GraphRelationship.relationship_type == rel_type_str,
        )
        res = await db.execute(stmt)
        relationship = res.scalar_one_or_none()

        if relationship:
            # Update existing relationship
            if obs_time > relationship.last_observed:
                relationship.last_observed = obs_time
            if obs_time < relationship.first_observed:
                relationship.first_observed = obs_time

            updated_obs = list(relationship.source_observation_ids)
            if source_observation_id and str(source_observation_id) not in updated_obs:
                updated_obs.append(str(source_observation_id))
            relationship.source_observation_ids = updated_obs

            updated_reports = list(relationship.related_report_ids)
            if report_id and str(report_id) not in updated_reports:
                updated_reports.append(str(report_id))
            relationship.related_report_ids = updated_reports

            updated_evidence = list(relationship.related_evidence_ids)
            if evidence_id and str(evidence_id) not in updated_evidence:
                updated_evidence.append(str(evidence_id))
            relationship.related_evidence_ids = updated_evidence

            relationship.updated_at = datetime.now(UTC)
            await db.flush()
            return relationship

        # Create new edge
        rel_ref = EntityReferenceGenerator.generate_relationship_reference(obs_time.year)
        if not confidence_explanation:
            confidence_explanation = (
                f"Edge {rel_type_str} established between {source_entity.safe_display_value} "
                f"and {target_entity.safe_display_value} via {relationship_origin}."
            )

        relationship = GraphRelationship(
            id=uuid.uuid4(),
            relationship_reference=rel_ref,
            source_entity_id=source_entity.id,
            target_entity_id=target_entity.id,
            relationship_type=rel_type_str,
            directionality=directionality,
            confidence=confidence,
            confidence_explanation=confidence_explanation,
            relationship_origin=relationship_origin,
            source_observation_ids=[str(source_observation_id)] if source_observation_id else [],
            related_report_ids=[str(report_id)] if report_id else [],
            related_evidence_ids=[str(evidence_id)] if evidence_id else [],
            first_observed=obs_time,
            last_observed=obs_time,
            created_by_id=created_by.id if created_by else None,
            analyst_reviewed_state=RelationshipReviewState.UNREVIEWED.value,
            is_dismissed=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        db.add(relationship)
        await db.flush()
        return relationship

    @classmethod
    async def get_neighborhood(
        cls,
        db: AsyncSession,
        center_entity_id: uuid.UUID | None = None,
        depth: int = 1,
        max_nodes: int = 50,
        max_edges: int = 100,
        entity_types: list[str] | None = None,
        relationship_types: list[str] | None = None,
        include_dismissed: bool = False,
        search_query: str | None = None,
    ) -> ThreatGraphCanvasResponse:
        """Bounded graph traversal returning canvas-ready nodes and edges."""
        bounded_depth = max(1, min(depth, 3))
        bounded_max_nodes = max(5, min(max_nodes, 150))
        bounded_max_edges = max(5, min(max_edges, 250))

        visited_nodes: dict[uuid.UUID, GraphEntity] = {}
        traversed_edges: dict[uuid.UUID, GraphRelationship] = {}

        # 1. Determine Seed Entities
        seed_entities: list[GraphEntity] = []

        if center_entity_id:
            c_stmt = sa.select(GraphEntity).where(GraphEntity.id == center_entity_id)
            c_res = await db.execute(c_stmt)
            center = c_res.scalar_one_or_none()
            if center:
                seed_entities.append(center)
        elif search_query:
            clean_q = search_query.strip().lower()
            s_stmt = (
                sa.select(GraphEntity)
                .where(
                    sa.or_(
                        GraphEntity.canonical_value.ilike(f"%{clean_q}%"),
                        GraphEntity.normalized_key.ilike(f"%{clean_q}%"),
                        GraphEntity.entity_reference.ilike(f"%{clean_q}%"),
                    ),
                    GraphEntity.status != EntityStatus.MERGED.value,
                )
                .limit(10)
            )
            s_res = await db.execute(s_stmt)
            seed_entities.extend(s_res.scalars().all())
        else:
            # Default overview: Top connected entities ordered by report and observation count
            top_stmt = (
                sa.select(GraphEntity)
                .where(GraphEntity.status != EntityStatus.MERGED.value)
                .order_by(
                    sa.desc(GraphEntity.report_count),
                    sa.desc(GraphEntity.observation_count),
                )
                .limit(15)
            )
            top_res = await db.execute(top_stmt)
            seed_entities.extend(top_res.scalars().all())

        if not seed_entities:
            return ThreatGraphCanvasResponse(
                nodes=[],
                edges=[],
                metadata={
                    "total_nodes": 0,
                    "total_edges": 0,
                    "center_id": str(center_entity_id) if center_entity_id else None,
                    "depth": bounded_depth,
                },
            )

        # 2. Bounded Breadth-First Search (BFS)
        queue: deque[tuple[uuid.UUID, int]] = deque()
        for seed in seed_entities:
            visited_nodes[seed.id] = seed
            queue.append((seed.id, 0))

        while queue and len(visited_nodes) < bounded_max_nodes:
            curr_id, curr_depth = queue.popleft()
            if curr_depth >= bounded_depth:
                continue

            # Query all outgoing and incoming relationships
            rel_stmt = sa.select(GraphRelationship).where(
                sa.or_(
                    GraphRelationship.source_entity_id == curr_id,
                    GraphRelationship.target_entity_id == curr_id,
                )
            )
            if not include_dismissed:
                rel_stmt = rel_stmt.where(GraphRelationship.is_dismissed.is_(False))
            if relationship_types:
                rel_stmt = rel_stmt.where(GraphRelationship.relationship_type.in_(relationship_types))

            rel_res = await db.execute(rel_stmt)
            active_rels = rel_res.scalars().all()

            for rel in active_rels:
                if len(traversed_edges) >= bounded_max_edges:
                    break
                traversed_edges[rel.id] = rel

                neighbor_id = rel.target_entity_id if rel.source_entity_id == curr_id else rel.source_entity_id
                if neighbor_id not in visited_nodes and len(visited_nodes) < bounded_max_nodes:
                    n_stmt = sa.select(GraphEntity).where(GraphEntity.id == neighbor_id)
                    n_res = await db.execute(n_stmt)
                    neighbor_entity = n_res.scalar_one_or_none()
                    if neighbor_entity:
                        if entity_types and neighbor_entity.entity_type not in entity_types:
                            continue
                        visited_nodes[neighbor_id] = neighbor_entity
                        queue.append((neighbor_id, curr_depth + 1))

        # 3. Calculate Node Degrees in Subgraph
        degree_map: dict[str, int] = {str(nid): 0 for nid in visited_nodes}
        for rel in traversed_edges.values():
            s_str = str(rel.source_entity_id)
            t_str = str(rel.target_entity_id)
            if s_str in degree_map:
                degree_map[s_str] += 1
            if t_str in degree_map:
                degree_map[t_str] += 1

        # 4. Serialize Canvas Nodes and Edges
        nodes: list[GraphNode] = []
        for entity in visited_nodes.values():
            nodes.append(
                GraphNode(
                    id=str(entity.id),
                    entity_reference=entity.entity_reference,
                    entity_type=entity.entity_type,
                    label=entity.canonical_value,
                    safe_label=entity.safe_display_value,
                    degree=degree_map.get(str(entity.id), 0),
                    report_count=entity.report_count,
                    risk_score=entity.risk_score,
                    status=entity.status,
                    verification_status=entity.verification_status,
                    first_seen=entity.first_seen,
                    last_seen=entity.last_seen,
                )
            )

        edges: list[GraphEdge] = []
        for rel in traversed_edges.values():
            # Only include edge if both source and target are in our visited set
            if rel.source_entity_id in visited_nodes and rel.target_entity_id in visited_nodes:
                edges.append(
                    GraphEdge(
                        id=str(rel.id),
                        relationship_reference=rel.relationship_reference,
                        source=str(rel.source_entity_id),
                        target=str(rel.target_entity_id),
                        relationship_type=rel.relationship_type,
                        label=rel.relationship_type.replace("_", " ").title(),
                        confidence=rel.confidence,
                        confidence_explanation=rel.confidence_explanation,
                        is_dismissed=rel.is_dismissed,
                        analyst_reviewed_state=rel.analyst_reviewed_state,
                        report_count=len(rel.related_report_ids),
                    )
                )

        return ThreatGraphCanvasResponse(
            nodes=nodes,
            edges=edges,
            metadata={
                "total_nodes": len(nodes),
                "total_edges": len(edges),
                "center_id": str(center_entity_id) if center_entity_id else None,
                "depth": bounded_depth,
                "truncated": len(visited_nodes) >= bounded_max_nodes or len(traversed_edges) >= bounded_max_edges,
            },
        )

    @classmethod
    async def find_shortest_path(
        cls,
        db: AsyncSession,
        source_id: uuid.UUID,
        target_id: uuid.UUID,
        max_depth: int = 4,
    ) -> dict[str, Any] | None:
        """Finds the shortest explainable path between two entities up to max_depth."""
        if source_id == target_id:
            return None

        s_stmt = sa.select(GraphEntity).where(GraphEntity.id == source_id)
        t_stmt = sa.select(GraphEntity).where(GraphEntity.id == target_id)
        s_entity = (await db.execute(s_stmt)).scalar_one_or_none()
        t_entity = (await db.execute(t_stmt)).scalar_one_or_none()

        if not s_entity or not t_entity:
            return None

        # Standard BFS for shortest unweighted path
        # queue stores (curr_node_id, [path_of_node_ids], [path_of_rel_ids])
        queue: deque[tuple[uuid.UUID, list[uuid.UUID], list[uuid.UUID]]] = deque()
        queue.append((source_id, [source_id], []))
        visited: set[uuid.UUID] = {source_id}

        found_path: tuple[list[uuid.UUID], list[uuid.UUID]] | None = None

        while queue:
            curr_id, node_path, rel_path = queue.popleft()
            if len(rel_path) >= max_depth:
                continue

            # Query active relationships
            rel_stmt = sa.select(GraphRelationship).where(
                sa.or_(
                    GraphRelationship.source_entity_id == curr_id,
                    GraphRelationship.target_entity_id == curr_id,
                ),
                GraphRelationship.is_dismissed.is_(False),
            )
            rels = (await db.execute(rel_stmt)).scalars().all()

            for rel in rels:
                neighbor_id = (
                    rel.target_entity_id if rel.source_entity_id == curr_id else rel.source_entity_id
                )
                if neighbor_id == target_id:
                    found_path = (node_path + [neighbor_id], rel_path + [rel.id])
                    break

                if neighbor_id not in visited:
                    visited.add(neighbor_id)
                    queue.append((neighbor_id, node_path + [neighbor_id], rel_path + [rel.id]))

            if found_path:
                break

        if not found_path:
            return None

        path_node_ids, path_rel_ids = found_path

        # Fetch all nodes and edges in the path
        nodes_stmt = sa.select(GraphEntity).where(GraphEntity.id.in_(path_node_ids))
        nodes_list = (await db.execute(nodes_stmt)).scalars().all()
        node_lookup = {n.id: n for n in nodes_list}

        rels_stmt = sa.select(GraphRelationship).where(GraphRelationship.id.in_(path_rel_ids))
        rels_list = (await db.execute(rels_stmt)).scalars().all()
        rel_lookup = {r.id: r for r in rels_list}

        # Build narrative explanation
        explanation_parts = [s_entity.safe_display_value]
        for rel_id in path_rel_ids:
            rel = rel_lookup[rel_id]
            explanation_parts.append(f"--[{rel.relationship_type}]-->")
            target_node = node_lookup[rel.target_entity_id] if rel.source_entity_id == s_entity.id else node_lookup[rel.source_entity_id]
            explanation_parts.append(target_node.safe_display_value)

        full_explanation = " ".join(explanation_parts)

        return {
            "source_reference": s_entity.entity_reference,
            "target_reference": t_entity.entity_reference,
            "path_length": len(path_rel_ids),
            "node_ids": [str(nid) for nid in path_node_ids],
            "rel_ids": [str(rid) for rid in path_rel_ids],
            "explanation": (
                f"Connection of length {len(path_rel_ids)} discovered: {full_explanation}. "
                "This path represents shared or co-occurring observables, not proof of criminal conspiracy."
            ),
        }

    @classmethod
    async def find_common_neighbors(
        cls,
        db: AsyncSession,
        entity_a_id: uuid.UUID,
        entity_b_id: uuid.UUID,
    ) -> dict[str, Any] | None:
        """Finds common observable entities connected to both Entity A and Entity B."""
        a_stmt = sa.select(GraphEntity).where(GraphEntity.id == entity_a_id)
        b_stmt = sa.select(GraphEntity).where(GraphEntity.id == entity_b_id)
        a_entity = (await db.execute(a_stmt)).scalar_one_or_none()
        b_entity = (await db.execute(b_stmt)).scalar_one_or_none()

        if not a_entity or not b_entity:
            return None

        # Query 1-hop neighbors of Entity A
        rel_a_stmt = sa.select(GraphRelationship).where(
            sa.or_(
                GraphRelationship.source_entity_id == entity_a_id,
                GraphRelationship.target_entity_id == entity_a_id,
            ),
            GraphRelationship.is_dismissed.is_(False),
        )
        rels_a = (await db.execute(rel_a_stmt)).scalars().all()
        neighbors_a = {
            r.target_entity_id if r.source_entity_id == entity_a_id else r.source_entity_id
            for r in rels_a
        }

        # Query 1-hop neighbors of Entity B
        rel_b_stmt = sa.select(GraphRelationship).where(
            sa.or_(
                GraphRelationship.source_entity_id == entity_b_id,
                GraphRelationship.target_entity_id == entity_b_id,
            ),
            GraphRelationship.is_dismissed.is_(False),
        )
        rels_b = (await db.execute(rel_b_stmt)).scalars().all()
        neighbors_b = {
            r.target_entity_id if r.source_entity_id == entity_b_id else r.source_entity_id
            for r in rels_b
        }

        common_ids = list(neighbors_a.intersection(neighbors_b))
        if not common_ids:
            return {
                "entity_a_reference": a_entity.entity_reference,
                "entity_b_reference": b_entity.entity_reference,
                "common_count": 0,
                "common_nodes": [],
                "explanation": f"No shared observables found between {a_entity.safe_display_value} and {b_entity.safe_display_value}.",
            }

        comm_stmt = sa.select(GraphEntity).where(GraphEntity.id.in_(common_ids))
        common_entities = (await db.execute(comm_stmt)).scalars().all()

        common_nodes = [
            GraphNode(
                id=str(e.id),
                entity_reference=e.entity_reference,
                entity_type=e.entity_type,
                label=e.canonical_value,
                safe_label=e.safe_display_value,
                degree=0,
                report_count=e.report_count,
                risk_score=e.risk_score,
                status=e.status,
                verification_status=e.verification_status,
                first_seen=e.first_seen,
                last_seen=e.last_seen,
            )
            for e in common_entities
        ]

        shared_names = [e.safe_display_value for e in common_entities[:3]]
        explanation = (
            f"{a_entity.safe_display_value} and {b_entity.safe_display_value} share {len(common_ids)} "
            f"observable(s) including: {', '.join(shared_names)}. This indicates co-occurrence in threat evidence."
        )

        return {
            "entity_a_reference": a_entity.entity_reference,
            "entity_b_reference": b_entity.entity_reference,
            "common_count": len(common_ids),
            "common_nodes": common_nodes,
            "explanation": explanation,
        }

    @classmethod
    async def merge_entities(
        cls,
        db: AsyncSession,
        source_entity_id: uuid.UUID,
        target_entity_id: uuid.UUID,
        performed_by: User,
        rationale: str,
    ) -> GraphEntity:
        """Transactionally merges source entity into target entity with full provenance and rollback snapshot."""
        if source_entity_id == target_entity_id:
            raise ValueError("Cannot merge an entity into itself.")

        s_stmt = sa.select(GraphEntity).where(GraphEntity.id == source_entity_id)
        t_stmt = sa.select(GraphEntity).where(GraphEntity.id == target_entity_id)
        source = (await db.execute(s_stmt)).scalar_one_or_none()
        target = (await db.execute(t_stmt)).scalar_one_or_none()

        if not source or not target:
            raise ValueError("Both source and target entities must exist to perform merge.")

        if source.status == EntityStatus.MERGED.value:
            raise ValueError(f"Source entity {source.entity_reference} is already merged.")

        # Ensure compatible entity types (e.g. domain to domain, or ipv4 to ipv4)
        if source.entity_type != target.entity_type:
            # Allow compatible IP address variations if needed, otherwise reject
            if not (source.entity_type in ("ipv4", "ipv6") and target.entity_type in ("ipv4", "ipv6")):
                raise ValueError(
                    f"Incompatible entity types cannot be merged: {source.entity_type} vs {target.entity_type}."
                )

        # Snapshot source entity state for audit and audit logging
        previous_state = {
            "source_id": str(source.id),
            "source_reference": source.entity_reference,
            "canonical_value": source.canonical_value,
            "normalized_key": source.normalized_key,
            "entity_type": source.entity_type,
            "observation_count": source.observation_count,
            "report_count": source.report_count,
            "scanner_count": source.scanner_count,
            "evidence_count": source.evidence_count,
        }

        # 1. Reassign all observations from source to target
        obs_update = (
            sa.update(EntityObservation)
            .where(EntityObservation.entity_id == source.id)
            .values(entity_id=target.id)
        )
        await db.execute(obs_update)

        # 2. Reassign all outgoing relationships
        rel_out_update = (
            sa.update(GraphRelationship)
            .where(
                GraphRelationship.source_entity_id == source.id,
                GraphRelationship.target_entity_id != target.id,  # Prevent self loop
            )
            .values(source_entity_id=target.id)
        )
        await db.execute(rel_out_update)

        # 3. Reassign all incoming relationships
        rel_in_update = (
            sa.update(GraphRelationship)
            .where(
                GraphRelationship.target_entity_id == source.id,
                GraphRelationship.source_entity_id != target.id,  # Prevent self loop
            )
            .values(target_entity_id=target.id)
        )
        await db.execute(rel_in_update)

        # Delete any accidental self loops created
        del_self_loops = sa.delete(GraphRelationship).where(
            GraphRelationship.source_entity_id == target.id,
            GraphRelationship.target_entity_id == target.id,
        )
        await db.execute(del_self_loops)

        # 4. Mark source entity as merged
        source.status = EntityStatus.MERGED.value
        source.merged_into_id = target.id
        source.updated_at = datetime.now(UTC)

        # 5. Update target entity counts
        target.observation_count += source.observation_count
        target.report_count += source.report_count
        target.scanner_count += source.scanner_count
        target.evidence_count += source.evidence_count
        target.last_seen = max(target.last_seen, source.last_seen)
        target.first_seen = min(target.first_seen, source.first_seen)
        target.updated_at = datetime.now(UTC)

        # 6. Record EntityMergeHistory audit entry
        merge_log = EntityMergeHistory(
            id=uuid.uuid4(),
            merged_entity_id=source.id,
            target_entity_id=target.id,
            performed_by_id=performed_by.id,
            rationale=rationale,
            previous_state_json=previous_state,
            created_at=datetime.now(UTC),
        )
        db.add(merge_log)
        await db.flush()

        return target

    @classmethod
    async def review_relationship(
        cls,
        db: AsyncSession,
        relationship_id: uuid.UUID,
        analyst_user: User,
        decision: str,
        rationale: str | None = None,
    ) -> GraphRelationship:
        """Confirms or dismisses a graph relationship edge with analyst rationale."""
        stmt = sa.select(GraphRelationship).where(GraphRelationship.id == relationship_id)
        res = await db.execute(stmt)
        rel = res.scalar_one_or_none()
        if not rel:
            raise ValueError("Relationship record not found.")

        if decision == "dismissed":
            rel.is_dismissed = True
            rel.analyst_reviewed_state = RelationshipReviewState.DISMISSED.value
        elif decision == "confirmed":
            rel.is_dismissed = False
            rel.analyst_reviewed_state = RelationshipReviewState.CONFIRMED.value
        else:
            raise ValueError("Decision must be either 'confirmed' or 'dismissed'.")

        rel.analyst_rationale = rationale
        rel.updated_at = datetime.now(UTC)
        await db.flush()
        return rel

    @classmethod
    async def get_graph_stats(cls, db: AsyncSession) -> ThreatGraphStats:
        """Calculates global ThreatGraph metrics and distributions."""
        # Total Entities
        ent_count_stmt = sa.select(sa.func.count(GraphEntity.id)).where(
            GraphEntity.status != EntityStatus.MERGED.value
        )
        total_entities = (await db.execute(ent_count_stmt)).scalar() or 0

        # Total Relationships
        rel_count_stmt = sa.select(sa.func.count(GraphRelationship.id)).where(
            GraphRelationship.is_dismissed.is_(False)
        )
        total_rels = (await db.execute(rel_count_stmt)).scalar() or 0

        # Total Observations
        obs_count_stmt = sa.select(sa.func.count(EntityObservation.id))
        total_obs = (await db.execute(obs_count_stmt)).scalar() or 0

        # Active Incidents Graphed
        inc_count_stmt = sa.select(sa.func.count(GraphEntity.id)).where(
            GraphEntity.entity_type == EntityType.INCIDENT.value,
            GraphEntity.status == EntityStatus.ACTIVE.value,
        )
        active_incidents = (await db.execute(inc_count_stmt)).scalar() or 0

        # Entity Type Breakdown
        type_stmt = (
            sa.select(GraphEntity.entity_type, sa.func.count(GraphEntity.id))
            .where(GraphEntity.status != EntityStatus.MERGED.value)
            .group_by(GraphEntity.entity_type)
        )
        type_res = await db.execute(type_stmt)
        entity_type_breakdown = {t: c for t, c in type_res.all()}

        # Relationship Type Breakdown
        rel_type_stmt = (
            sa.select(GraphRelationship.relationship_type, sa.func.count(GraphRelationship.id))
            .where(GraphRelationship.is_dismissed.is_(False))
            .group_by(GraphRelationship.relationship_type)
        )
        rel_type_res = await db.execute(rel_type_stmt)
        relationship_type_breakdown = {t: c for t, c in rel_type_res.all()}

        # Top Shared Entities (observables present in multiple reports)
        top_stmt = (
            sa.select(GraphEntity)
            .where(
                GraphEntity.entity_type != EntityType.INCIDENT.value,
                GraphEntity.status == EntityStatus.ACTIVE.value,
                GraphEntity.report_count > 1,
            )
            .order_by(sa.desc(GraphEntity.report_count), sa.desc(GraphEntity.observation_count))
            .limit(10)
        )
        top_res = await db.execute(top_stmt)
        top_entities = [
            {
                "reference": e.entity_reference,
                "type": e.entity_type,
                "safe_label": e.safe_display_value,
                "report_count": e.report_count,
                "observation_count": e.observation_count,
            }
            for e in top_res.scalars().all()
        ]

        return ThreatGraphStats(
            total_entities=total_entities,
            total_relationships=total_rels,
            total_observations=total_obs,
            active_incidents_graphed=active_incidents,
            entity_type_breakdown=entity_type_breakdown,
            relationship_type_breakdown=relationship_type_breakdown,
            top_shared_entities=top_entities,
        )

    @classmethod
    async def get_entity_detail(
        cls,
        db: AsyncSession,
        entity_id_or_ref: str,
    ) -> dict[str, Any] | None:
        """Fetches full entity dossier including observations and connected incident references."""
        stmt = (
            sa.select(GraphEntity)
            .options(selectinload(GraphEntity.observations))
            .where(
                sa.or_(
                    GraphEntity.entity_reference == entity_id_or_ref,
                    GraphEntity.id == (uuid.UUID(entity_id_or_ref) if cls._is_uuid(entity_id_or_ref) else None),
                )
            )
        )
        res = await db.execute(stmt)
        entity = res.scalar_one_or_none()
        if not entity:
            return None

        # Fetch connected incident references via relationships
        rel_stmt = sa.select(GraphRelationship).where(
            sa.or_(
                GraphRelationship.source_entity_id == entity.id,
                GraphRelationship.target_entity_id == entity.id,
            ),
            GraphRelationship.is_dismissed.is_(False),
        )
        rels = (await db.execute(rel_stmt)).scalars().all()

        incident_refs: set[str] = set()
        for r in rels:
            for rep_id in r.related_report_ids:
                incident_refs.add(rep_id)

        # Also add any reports linked directly via observations
        for obs in entity.observations:
            if obs.report_id:
                incident_refs.add(obs.source_record_id)

        degree = len(rels)

        return {
            "entity": entity,
            "observations": entity.observations[:50],
            "connected_incident_references": sorted(incident_refs),
            "degree": degree,
        }

    @classmethod
    def _is_uuid(cls, val: str) -> bool:
        try:
            uuid.UUID(val)
            return True
        except ValueError:
            return False

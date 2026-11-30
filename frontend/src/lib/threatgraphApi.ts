/**
 * API client library for Phase 6 ThreatGraph Intelligence Canvas and Workstation.
 */

import { apiRequest } from "@/lib/api";
import {
  CommonNeighborsResponse,
  GraphEntityDetailResponse,
  GraphEntityResponse,
  GraphRelationshipResponse,
  PathSearchResponse,
  ThreatGraphCanvasResponse,
  ThreatGraphStats,
} from "@/types/threatgraph";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface CanvasQueryParams {
  center_id?: string;
  depth?: number;
  max_nodes?: number;
  max_edges?: number;
  entity_types?: string[];
  relationship_types?: string[];
  include_dismissed?: boolean;
  q?: string;
}

export async function fetchThreatGraphCanvas(
  params?: CanvasQueryParams
): Promise<ThreatGraphCanvasResponse> {
  const query = new URLSearchParams();
  if (params?.center_id) query.set("center_id", params.center_id);
  if (params?.depth) query.set("depth", params.depth.toString());
  if (params?.max_nodes) query.set("max_nodes", params.max_nodes.toString());
  if (params?.max_edges) query.set("max_edges", params.max_edges.toString());
  if (params?.include_dismissed) query.set("include_dismissed", "true");
  if (params?.q) query.set("q", params.q);

  if (params?.entity_types && params.entity_types.length > 0) {
    params.entity_types.forEach((t) => query.append("entity_types", t));
  }
  if (params?.relationship_types && params.relationship_types.length > 0) {
    params.relationship_types.forEach((r) => query.append("relationship_types", r));
  }

  const qs = query.toString();
  return apiRequest<ThreatGraphCanvasResponse>(
    `/api/v1/analyst/threatgraph${qs ? `?${qs}` : ""}`
  );
}

export async function fetchThreatGraphStats(): Promise<ThreatGraphStats> {
  return apiRequest<ThreatGraphStats>("/api/v1/analyst/threatgraph/stats");
}

export interface ListEntitiesParams {
  q?: string;
  entity_type?: string;
  status?: string;
  page?: number;
  page_size?: number;
}

export interface EntityListResponse {
  items: GraphEntityResponse[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export async function listEntities(
  params?: ListEntitiesParams
): Promise<EntityListResponse> {
  const query = new URLSearchParams();
  if (params?.q) query.set("q", params.q);
  if (params?.entity_type) query.set("entity_type", params.entity_type);
  if (params?.status) query.set("status", params.status);
  if (params?.page) query.set("page", params.page.toString());
  if (params?.page_size) query.set("page_size", params.page_size.toString());

  const qs = query.toString();
  return apiRequest<EntityListResponse>(
    `/api/v1/analyst/threatgraph/entities${qs ? `?${qs}` : ""}`
  );
}

export async function fetchEntityDetail(
  idOrRef: string
): Promise<GraphEntityDetailResponse> {
  return apiRequest<GraphEntityDetailResponse>(
    `/api/v1/analyst/threatgraph/entities/${encodeURIComponent(idOrRef)}`
  );
}

export async function fetchEntityNeighbors(
  idOrRef: string,
  depth: number = 1
): Promise<ThreatGraphCanvasResponse> {
  return apiRequest<ThreatGraphCanvasResponse>(
    `/api/v1/analyst/threatgraph/entities/${encodeURIComponent(idOrRef)}/neighbors?depth=${depth}`
  );
}

export async function verifyEntity(
  entityId: string,
  verificationStatus: string,
  analystNotes?: string
): Promise<GraphEntityResponse> {
  return apiRequest<GraphEntityResponse>(
    `/api/v1/analyst/threatgraph/entities/${entityId}/verify`,
    {
      method: "POST",
      body: JSON.stringify({
        verification_status: verificationStatus,
        analyst_notes: analystNotes || null,
      }),
    }
  );
}

export async function mergeEntities(
  sourceEntityId: string,
  targetEntityId: string,
  rationale: string
): Promise<GraphEntityResponse> {
  return apiRequest<GraphEntityResponse>(
    "/api/v1/analyst/threatgraph/entities/merge",
    {
      method: "POST",
      body: JSON.stringify({
        source_entity_id: sourceEntityId,
        target_entity_id: targetEntityId,
        rationale,
      }),
    }
  );
}

export async function createAnalystRelationship(
  sourceEntityId: string,
  targetEntityId: string,
  relationshipType: string,
  rationale: string,
  confidence: string = "medium"
): Promise<GraphRelationshipResponse> {
  return apiRequest<GraphRelationshipResponse>(
    "/api/v1/analyst/threatgraph/relationships",
    {
      method: "POST",
      body: JSON.stringify({
        source_entity_id: sourceEntityId,
        target_entity_id: targetEntityId,
        relationship_type: relationshipType,
        rationale,
        confidence,
      }),
    }
  );
}

export async function reviewRelationship(
  relationshipId: string,
  decision: "confirmed" | "dismissed",
  rationale?: string
): Promise<GraphRelationshipResponse> {
  return apiRequest<GraphRelationshipResponse>(
    `/api/v1/analyst/threatgraph/relationships/${relationshipId}/review`,
    {
      method: "POST",
      body: JSON.stringify({
        decision,
        rationale: rationale || null,
      }),
    }
  );
}

export async function findShortestPath(
  sourceId: string,
  targetId: string,
  maxDepth: number = 4
): Promise<PathSearchResponse> {
  return apiRequest<PathSearchResponse>(
    `/api/v1/analyst/threatgraph/paths?source_id=${encodeURIComponent(sourceId)}&target_id=${encodeURIComponent(targetId)}&max_depth=${maxDepth}`
  );
}

export async function findCommonNeighbors(
  entityAId: string,
  entityBId: string
): Promise<CommonNeighborsResponse> {
  return apiRequest<CommonNeighborsResponse>(
    `/api/v1/analyst/threatgraph/common-neighbors?entity_a_id=${encodeURIComponent(entityAId)}&entity_b_id=${encodeURIComponent(entityBId)}`
  );
}

export async function reconcileGraph(): Promise<{
  status: string;
  reports_synced: number;
  scans_synced: number;
  evidence_synced: number;
  total_graph_entities: number;
  duration_seconds: number;
}> {
  return apiRequest("/api/v1/analyst/threatgraph/reconcile", {
    method: "POST",
  });
}

export async function fetchSyncStatus(): Promise<{
  status: string;
  total_entities: number;
  total_relationships: number;
  checked_at: string;
}> {
  return apiRequest("/api/v1/analyst/threatgraph/sync-status");
}

export function getGraphExportUrl(format: "json" | "csv", centerId?: string, depth: number = 2): string {
  const query = new URLSearchParams({ format, depth: depth.toString() });
  if (centerId) query.set("center_id", centerId);
  return `${API_BASE}/api/v1/analyst/threatgraph/export?${query.toString()}`;
}

"use client";

import React, { useEffect, useState, useCallback } from "react";
import {
  Share2,
  RefreshCw,
  Download,
  Filter,
  Search,
  Layers,
  Database,
  Table,
  CheckCircle2,
  AlertCircle,
  FileSpreadsheet,
} from "lucide-react";
import { ApplicationShell } from "@/components/ApplicationShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { ThreatGraphCanvas } from "@/components/threatgraph/ThreatGraphCanvas";
import { EntityDetailPanel } from "@/components/threatgraph/EntityDetailPanel";
import { RelationshipDetailPanel } from "@/components/threatgraph/RelationshipDetailPanel";
import { MergeEntityModal } from "@/components/threatgraph/MergeEntityModal";
import { PathFinderModal } from "@/components/threatgraph/PathFinderModal";
import {
  fetchThreatGraphCanvas,
  fetchThreatGraphStats,
  listEntities,
  reconcileGraph,
  getGraphExportUrl,
} from "@/lib/threatgraphApi";
import {
  GraphEdge,
  GraphEntityResponse,
  GraphNode,
  ThreatGraphStats,
} from "@/types/threatgraph";

export default function ThreatGraphWorkstationPage() {
  const [activeTab, setActiveTab] = useState<"canvas" | "inventory">("canvas");
  const [nodes, setNodes] = useState<GraphNode[]>([]);
  const [edges, setEdges] = useState<GraphEdge[]>([]);
  const [stats, setStats] = useState<ThreatGraphStats | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isReconciling, setIsReconciling] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [notification, setNotification] = useState<string | null>(null);

  // Search and Filters
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedDepth, setSelectedDepth] = useState(1);
  const [selectedMaxNodes, setSelectedMaxNodes] = useState(50);
  const [selectedEntityType, setSelectedEntityType] = useState<string>("all");
  const [includeDismissed, setIncludeDismissed] = useState(false);

  // Selection
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [selectedEdge, setSelectedEdge] = useState<GraphEdge | null>(null);

  // Modals
  const [mergeModalNode, setMergeModalNode] = useState<GraphNode | null>(null);
  const [pathModalNode, setPathModalNode] = useState<GraphNode | null>(null);

  // Tabular Directory State
  const [inventoryItems, setInventoryItems] = useState<GraphEntityResponse[]>([]);
  const [inventoryTotal, setInventoryTotal] = useState(0);
  const [inventoryPage, setInventoryPage] = useState(1);
  const [isInventoryLoading, setIsInventoryLoading] = useState(false);

  // Load Graph Canvas Data
  const loadGraphData = useCallback(async (centerId?: string) => {
    try {
      setIsLoading(true);
      const entityTypes =
        selectedEntityType !== "all" ? [selectedEntityType] : undefined;

      const res = await fetchThreatGraphCanvas({
        center_id: centerId,
        depth: selectedDepth,
        max_nodes: selectedMaxNodes,
        entity_types: entityTypes,
        include_dismissed: includeDismissed,
        q: searchQuery.trim() || undefined,
      });

      setErrorMessage(null);
      setNodes(res.nodes);
      setEdges(res.edges);
    } catch (err) {
      setErrorMessage(
        err instanceof Error ? err.message : "Failed to load ThreatGraph data."
      );
    } finally {
      setIsLoading(false);
    }
  }, [selectedDepth, selectedMaxNodes, selectedEntityType, includeDismissed, searchQuery]);

  // Load Telemetry Stats
  const loadStats = useCallback(async () => {
    try {
      const s = await fetchThreatGraphStats();
      setStats(s);
    } catch {
      // Ignored
    }
  }, []);

  // Initial Data Fetch
  useEffect(() => {
    loadGraphData();
    loadStats();
  }, [loadGraphData, loadStats]);

  // Load Tabular Inventory
  const loadInventory = useCallback(async () => {
    try {
      setIsInventoryLoading(true);
      const res = await listEntities({
        page: inventoryPage,
        page_size: 20,
        entity_type: selectedEntityType !== "all" ? selectedEntityType : undefined,
        q: searchQuery.trim() || undefined,
      });
      setInventoryItems(res.items);
      setInventoryTotal(res.total);
    } catch {
      // Handled gracefully
    } finally {
      setIsInventoryLoading(false);
    }
  }, [inventoryPage, selectedEntityType, searchQuery]);

  useEffect(() => {
    if (activeTab === "inventory") {
      loadInventory();
    }
  }, [activeTab, loadInventory]);

  // Trigger Reconcile & Backfill
  const handleReconcile = async () => {
    try {
      setIsReconciling(true);
      setNotification(null);
      const res = await reconcileGraph();
      setNotification(
        `Reconciliation complete: Synced ${res.reports_synced} reports, ${res.scans_synced} scans in ${res.duration_seconds}s.`
      );
      await loadGraphData();
      await loadStats();
      if (activeTab === "inventory") await loadInventory();
    } catch (err: any) {
      setNotification(err?.message || "Reconciliation failed.");
    } finally {
      setIsReconciling(false);
      setTimeout(() => setNotification(null), 6000);
    }
  };

  // Node Expansion (Double click or inspector action)
  const handleExpandNode = async (node: GraphNode) => {
    await loadGraphData(node.id);
  };

  return (
    <ProtectedRoute requiredRole="analyst">
    <ApplicationShell>
      <div className="flex flex-col h-[calc(100vh-3.5rem)] overflow-hidden bg-vyuh-canvas text-vyuh-text-primary">
        {errorMessage && (
          <div
            role="alert"
            className="mx-4 mt-3 p-2.5 rounded-sm bg-vyuh-severity-critical-bg border border-vyuh-severity-critical-border flex items-center justify-between text-xs text-vyuh-severity-critical"
          >
            <span>{errorMessage}</span>
            <button
              type="button"
              onClick={() => loadGraphData()}
              className="px-2 py-1 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline text-vyuh-text-primary font-mono text-[11px]"
            >
              Retry
            </button>
          </div>
        )}
        <div className="px-4 py-1.5 bg-vyuh-elevated/60 border-b border-vyuh-border-subtle text-[11px] font-mono text-vyuh-text-muted">
          Observed relationships indicate technical indicator overlap for analyst review, not confirmed legal attribution.
        </div>
        {/* Top Operational Telemetry Bar */}
        <header className="border-b border-vyuh-border-hairline bg-vyuh-elevated px-4 py-2 flex flex-wrap items-center justify-between gap-3 shrink-0">
          <div className="flex items-center space-x-3">
            <div className="p-1.5 bg-cyan-950/40 border border-cyan-800 rounded-xs text-cyan-400">
              <Share2 className="h-4 w-4" />
            </div>
            <div>
              <h1 className="text-sm font-semibold text-vyuh-text-primary flex items-center space-x-2">
                <span>ThreatGraph Intelligence Canvas</span>
                <span className="text-[10px] font-mono px-1.5 py-0.5 rounded-xs bg-cyan-950 text-cyan-300 border border-cyan-800">
                  Phase 6
                </span>
              </h1>
              <p className="text-[11px] text-vyuh-text-secondary">
                Cross-incident entity correlation and explainable link analysis
              </p>
            </div>
          </div>

          {/* Telemetry Stats Chips */}
          <div className="flex items-center space-x-2 text-xs">
            <div className="px-2.5 py-1 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs flex items-center space-x-1.5">
              <span className="text-[10px] uppercase font-mono text-vyuh-text-muted">Entities:</span>
              <span className="font-mono font-semibold text-cyan-400">
                {stats?.total_entities || nodes.length}
              </span>
            </div>
            <div className="px-2.5 py-1 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs flex items-center space-x-1.5">
              <span className="text-[10px] uppercase font-mono text-vyuh-text-muted">Links:</span>
              <span className="font-mono font-semibold text-sky-400">
                {stats?.total_relationships || edges.length}
              </span>
            </div>
            <div className="px-2.5 py-1 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs flex items-center space-x-1.5">
              <span className="text-[10px] uppercase font-mono text-vyuh-text-muted">Reports Graphed:</span>
              <span className="font-mono font-semibold text-emerald-400">
                {stats?.active_incidents_graphed || 0}
              </span>
            </div>

            {/* Backfill & Export Controls */}
            <div className="w-[1px] h-4 bg-vyuh-border-hairline mx-1" />
            <button
              onClick={handleReconcile}
              disabled={isReconciling}
              className="px-2.5 py-1 bg-vyuh-surface hover:bg-vyuh-surface-hover border border-vyuh-border-hairline text-vyuh-text-secondary hover:text-cyan-400 rounded-xs flex items-center space-x-1.5 text-xs transition-colors disabled:opacity-50"
              title="Synchronize all reports, scans, and evidence metadata into ThreatGraph"
            >
              <RefreshCw className={`h-3 w-3 ${isReconciling ? "animate-spin" : ""}`} />
              <span>{isReconciling ? "Syncing…" : "Reconcile"}</span>
            </button>
            <a
              href={getGraphExportUrl("json", selectedNode?.id, selectedDepth)}
              download
              className="px-2.5 py-1 bg-vyuh-surface hover:bg-vyuh-surface-hover border border-vyuh-border-hairline text-vyuh-text-secondary hover:text-vyuh-text-primary rounded-xs flex items-center space-x-1.5 text-xs transition-colors"
              title="Export sanitized intelligence graph"
            >
              <Download className="h-3 w-3" />
              <span>Export</span>
            </a>
          </div>
        </header>

        {/* Global Notification Banner */}
        {notification && (
          <div className="bg-cyan-950/60 border-b border-cyan-800/80 px-4 py-1.5 text-xs text-cyan-200 flex items-center justify-between">
            <span className="flex items-center space-x-2 font-mono">
              <CheckCircle2 className="h-3.5 w-3.5 text-cyan-400" />
              <span>{notification}</span>
            </span>
            <button
              onClick={() => setNotification(null)}
              className="text-cyan-400 hover:text-cyan-200 text-xs font-mono"
            >
              Dismiss
            </button>
          </div>
        )}

        {/* Query & Filter Toolbar */}
        <div className="border-b border-vyuh-border-hairline bg-vyuh-surface/80 px-4 py-2 flex flex-wrap items-center justify-between gap-2 shrink-0">
          <div className="flex items-center space-x-2 flex-1 max-w-md">
            <div className="relative w-full">
              <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-vyuh-text-muted" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    loadGraphData();
                    if (activeTab === "inventory") loadInventory();
                  }
                }}
                placeholder="Search domain, IP, phone, UPI, or incident reference…"
                className="w-full bg-vyuh-canvas border border-vyuh-border-hairline rounded-xs pl-8 pr-3 py-1.5 text-xs text-vyuh-text-primary focus:border-cyan-500 focus:outline-hidden"
              />
            </div>
            <button
              onClick={() => {
                loadGraphData();
                if (activeTab === "inventory") loadInventory();
              }}
              className="px-3 py-1.5 bg-vyuh-elevated border border-vyuh-border-hairline hover:bg-vyuh-surface text-xs font-mono text-cyan-400 rounded-xs"
            >
              Filter
            </button>
          </div>

          {/* Filter Dropdowns and View Switcher */}
          <div className="flex items-center space-x-2 text-xs">
            {/* Entity Type Filter */}
            <select
              value={selectedEntityType}
              onChange={(e) => setSelectedEntityType(e.target.value)}
              className="bg-vyuh-canvas border border-vyuh-border-hairline rounded-xs px-2.5 py-1.5 text-xs text-vyuh-text-secondary"
            >
              <option value="all">All Entity Types</option>
              <option value="incident">Incidents Only</option>
              <option value="domain">Domains</option>
              <option value="url">URLs</option>
              <option value="ipv4">IPv4 Addresses</option>
              <option value="phone">Phone Numbers</option>
              <option value="email">Emails</option>
              <option value="upi_id">UPI Identifiers</option>
              <option value="crypto_address">Crypto Addresses</option>
              <option value="organization_brand">Impersonated Brands</option>
            </select>

            {/* Depth Selector */}
            <select
              value={selectedDepth}
              onChange={(e) => setSelectedDepth(Number(e.target.value))}
              className="bg-vyuh-canvas border border-vyuh-border-hairline rounded-xs px-2 py-1.5 text-xs text-vyuh-text-secondary"
            >
              <option value={1}>1-Hop Depth</option>
              <option value={2}>2-Hop Depth</option>
              <option value={3}>3-Hop Depth</option>
            </select>

            {/* Max Nodes */}
            <select
              value={selectedMaxNodes}
              onChange={(e) => setSelectedMaxNodes(Number(e.target.value))}
              className="bg-vyuh-canvas border border-vyuh-border-hairline rounded-xs px-2 py-1.5 text-xs text-vyuh-text-secondary"
            >
              <option value={30}>30 Nodes</option>
              <option value={50}>50 Nodes</option>
              <option value={100}>100 Nodes</option>
            </select>

            {/* Include Dismissed */}
            <label className="flex items-center space-x-1.5 text-vyuh-text-secondary cursor-pointer select-none">
              <input
                type="checkbox"
                checked={includeDismissed}
                onChange={(e) => setIncludeDismissed(e.target.checked)}
                className="rounded-xs border-vyuh-border-hairline bg-vyuh-canvas text-cyan-500 focus:ring-0"
              />
              <span className="text-[11px]">Show Dismissed</span>
            </label>

            <div className="w-[1px] h-4 bg-vyuh-border-hairline mx-1" />

            {/* View Mode Toggle */}
            <div className="flex bg-vyuh-canvas border border-vyuh-border-hairline rounded-xs p-0.5">
              <button
                onClick={() => setActiveTab("canvas")}
                className={`px-2.5 py-1 text-xs rounded-xs flex items-center space-x-1 transition-colors ${
                  activeTab === "canvas"
                    ? "bg-cyan-950 text-cyan-300 border border-cyan-800"
                    : "text-vyuh-text-secondary hover:text-vyuh-text-primary"
                }`}
              >
                <Layers className="h-3 w-3" />
                <span>Canvas</span>
              </button>
              <button
                onClick={() => setActiveTab("inventory")}
                className={`px-2.5 py-1 text-xs rounded-xs flex items-center space-x-1 transition-colors ${
                  activeTab === "inventory"
                    ? "bg-cyan-950 text-cyan-300 border border-cyan-800"
                    : "text-vyuh-text-secondary hover:text-vyuh-text-primary"
                }`}
              >
                <Table className="h-3 w-3" />
                <span>Directory</span>
              </button>
            </div>
          </div>
        </div>

        {/* Main Workstation Workspace */}
        <div className="flex-1 flex overflow-hidden relative">
          {activeTab === "canvas" ? (
            <>
              {/* Central Graph Canvas Workspace */}
              <div className="flex-1 h-full relative">
                <ThreatGraphCanvas
                  nodes={nodes}
                  edges={edges}
                  selectedNodeId={selectedNode?.id}
                  selectedEdgeId={selectedEdge?.id}
                  onSelectNode={(node) => {
                    setSelectedNode(node);
                    setSelectedEdge(null);
                  }}
                  onSelectEdge={(edge) => {
                    setSelectedEdge(edge);
                    setSelectedNode(null);
                  }}
                  onExpandNode={handleExpandNode}
                  isLoading={isLoading}
                />
              </div>

              {/* Collapsible Inspector Drawer: Node Dossier or Edge Detail */}
              {selectedNode && (
                <EntityDetailPanel
                  node={selectedNode}
                  onClose={() => setSelectedNode(null)}
                  onExpand={handleExpandNode}
                  onOpenMergeModal={(node) => setMergeModalNode(node)}
                  onOpenPathModal={(node) => setPathModalNode(node)}
                  onEntityUpdated={() => {
                    loadGraphData();
                    loadStats();
                  }}
                />
              )}

              {selectedEdge && (
                <RelationshipDetailPanel
                  edge={selectedEdge}
                  onClose={() => setSelectedEdge(null)}
                  onEdgeUpdated={() => {
                    loadGraphData();
                    loadStats();
                  }}
                />
              )}
            </>
          ) : (
            /* Accessible High-Density Entity Directory Table */
            <div className="flex-1 p-4 overflow-y-auto bg-vyuh-canvas space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-sm font-semibold text-vyuh-text-primary">
                    Canonical Threat Entity Directory
                  </h3>
                  <p className="text-xs text-vyuh-text-secondary">
                    Accessible tabular inventory of resolved observables across all incidents
                  </p>
                </div>
                <span className="text-xs font-mono text-cyan-400">
                  {inventoryTotal} Entities
                </span>
              </div>

              <div className="border border-vyuh-border-hairline rounded-sm overflow-hidden bg-vyuh-elevated">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="bg-vyuh-surface border-b border-vyuh-border-hairline text-vyuh-text-muted font-mono uppercase text-[10px]">
                      <th className="py-2.5 px-3">Reference</th>
                      <th className="py-2.5 px-3">Type</th>
                      <th className="py-2.5 px-3">Safe Observable</th>
                      <th className="py-2.5 px-3 text-right">Reports</th>
                      <th className="py-2.5 px-3 text-right">Observations</th>
                      <th className="py-2.5 px-3">Status</th>
                      <th className="py-2.5 px-3">Last Seen</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-vyuh-border-hairline/60">
                    {isInventoryLoading ? (
                      <tr>
                        <td colSpan={7} className="py-8 text-center text-vyuh-text-muted">
                          Loading entity inventory…
                        </td>
                      </tr>
                    ) : inventoryItems.length > 0 ? (
                      inventoryItems.map((item) => (
                        <tr
                          key={item.id}
                          onClick={() => {
                            // Find matching node or center on canvas
                            const match = nodes.find((n) => n.id === item.id);
                            if (match) setSelectedNode(match);
                            setActiveTab("canvas");
                          }}
                          className="hover:bg-vyuh-surface cursor-pointer transition-colors"
                        >
                          <td className="py-2.5 px-3 font-mono text-cyan-400">
                            {item.entity_reference}
                          </td>
                          <td className="py-2.5 px-3">
                            <span className="text-[10px] font-mono uppercase px-1.5 py-0.5 rounded-xs bg-vyuh-surface border border-vyuh-border-hairline text-vyuh-text-secondary">
                              {item.entity_type}
                            </span>
                          </td>
                          <td className="py-2.5 px-3 font-mono text-vyuh-text-primary break-all max-w-xs">
                            {item.safe_display_value || (item as any).safe_label || item.canonical_value}
                          </td>
                          <td className="py-2.5 px-3 text-right font-mono text-vyuh-text-primary">
                            {item.report_count}
                          </td>
                          <td className="py-2.5 px-3 text-right font-mono text-vyuh-text-secondary">
                            {item.observation_count}
                          </td>
                          <td className="py-2.5 px-3 font-mono text-[11px]">
                            <span
                              className={`px-1.5 py-0.5 rounded-xs uppercase text-[10px] ${
                                item.verification_status === "analyst_verified"
                                  ? "text-emerald-400 bg-emerald-950/40"
                                  : "text-vyuh-text-muted"
                              }`}
                            >
                              {item.verification_status.replace(/_/g, " ")}
                            </span>
                          </td>
                          <td className="py-2.5 px-3 font-mono text-[11px] text-vyuh-text-muted">
                            {new Date(item.last_seen).toLocaleDateString()}
                          </td>
                        </tr>
                      ))
                    ) : (
                      <tr>
                        <td colSpan={7} className="py-8 text-center text-vyuh-text-muted italic">
                          No entities match the current criteria.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>

              {/* Pagination */}
              {inventoryTotal > 20 && (
                <div className="flex items-center justify-between text-xs text-vyuh-text-secondary">
                  <span>Page {inventoryPage}</span>
                  <div className="space-x-1.5">
                    <button
                      disabled={inventoryPage <= 1}
                      onClick={() => setInventoryPage((p) => Math.max(1, p - 1))}
                      className="px-2.5 py-1 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs disabled:opacity-50"
                    >
                      Previous
                    </button>
                    <button
                      disabled={inventoryPage * 20 >= inventoryTotal}
                      onClick={() => setInventoryPage((p) => p + 1)}
                      className="px-2.5 py-1 bg-vyuh-surface border border-vyuh-border-hairline rounded-xs disabled:opacity-50"
                    >
                      Next
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Modal Dialogs */}
        {mergeModalNode && (
          <MergeEntityModal
            sourceNode={mergeModalNode}
            onClose={() => setMergeModalNode(null)}
            onMerged={async () => {
              setMergeModalNode(null);
              await loadGraphData();
              await loadStats();
            }}
          />
        )}

        {pathModalNode && (
          <PathFinderModal
            sourceNode={pathModalNode}
            onClose={() => setPathModalNode(null)}
          />
        )}
      </div>
    </ApplicationShell>
    </ProtectedRoute>
  );
}

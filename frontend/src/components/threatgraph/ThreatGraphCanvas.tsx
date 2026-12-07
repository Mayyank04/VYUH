"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Globe,
  Link as LinkIcon,
  Server,
  Mail,
  Phone,
  CreditCard,
  Building2,
  ShieldAlert,
  Coins,
  ZoomIn,
  ZoomOut,
  Maximize2,
  RotateCcw,
  LayoutGrid,
  Layers,
} from "lucide-react";
import { GraphEdge, GraphNode } from "@/types/threatgraph";

interface ThreatGraphCanvasProps {
  nodes: GraphNode[];
  edges: GraphEdge[];
  selectedNodeId?: string | null;
  selectedEdgeId?: string | null;
  onSelectNode: (node: GraphNode | null) => void;
  onSelectEdge: (edge: GraphEdge | null) => void;
  onExpandNode?: (node: GraphNode) => void;
  isLoading?: boolean;
}

interface NodePosition {
  x: number;
  y: number;
  vx: number;
  vy: number;
  fixed?: boolean;
}

export function ThreatGraphCanvas({
  nodes,
  edges,
  selectedNodeId,
  selectedEdgeId,
  onSelectNode,
  onSelectEdge,
  onExpandNode,
  isLoading = false,
}: ThreatGraphCanvasProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [dimensions, setDimensions] = useState({ width: 800, height: 600 });
  const [zoom, setZoom] = useState(1.0);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [isPanning, setIsPanning] = useState(false);
  const [startPan, setStartPan] = useState({ x: 0, y: 0 });
  const [showEdgeLabels, setShowEdgeLabels] = useState(true);

  // Dragging individual nodes
  const [draggedNodeId, setDraggedNodeId] = useState<string | null>(null);

  // Node position map: node.id -> NodePosition
  const positionsRef = useRef<Map<string, NodePosition>>(new Map());
  const [, setTick] = useState(0);

  // Resize observer to maintain canvas size
  useEffect(() => {
    const handleResize = () => {
      if (containerRef.current) {
        const { clientWidth, clientHeight } = containerRef.current;
        if (clientWidth > 0 && clientHeight > 0) {
          setDimensions({ width: clientWidth, height: clientHeight });
        }
      }
    };
    handleResize();
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, []);

  // Force-directed layout calculation
  const runLayoutSimulation = useCallback(() => {
    const { width, height } = dimensions;
    const cx = width / 2;
    const cy = height / 2;
    const currentPositions = positionsRef.current;

    // Initialize missing node positions around center in radial pattern
    nodes.forEach((node, idx) => {
      if (!currentPositions.has(node.id)) {
        const angle = (idx / Math.max(nodes.length, 1)) * 2 * Math.PI;
        const radius = 120 + Math.min(idx * 15, 200);
        currentPositions.set(node.id, {
          x: cx + Math.cos(angle) * radius,
          y: cy + Math.sin(angle) * radius,
          vx: 0,
          vy: 0,
        });
      }
    });

    // Remove deleted nodes
    const validIds = new Set(nodes.map((n) => n.id));
    for (const id of currentPositions.keys()) {
      if (!validIds.has(id)) {
        currentPositions.delete(id);
      }
    }

    // Run force calculation ticks
    const iterations = 80;
    const k = Math.sqrt((width * height) / Math.max(nodes.length, 1)) * 0.8;

    for (let iter = 0; iter < iterations; iter++) {
      const temp = 1.0 - iter / iterations; // Cooling factor

      // 1. Repulsion between all nodes
      for (let i = 0; i < nodes.length; i++) {
        const n1 = nodes[i];
        const p1 = currentPositions.get(n1.id);
        if (!p1 || p1.fixed) continue;

        for (let j = i + 1; j < nodes.length; j++) {
          const n2 = nodes[j];
          const p2 = currentPositions.get(n2.id);
          if (!p2) continue;

          const dx = p1.x - p2.x;
          const dy = p1.y - p2.y;
          const dist = Math.sqrt(dx * dx + dy * dy) || 1.0;
          if (dist < 400) {
            const force = ((k * k) / dist) * 0.15;
            const fx = (dx / dist) * force;
            const fy = (dy / dist) * force;

            if (!p1.fixed) {
              p1.vx += fx;
              p1.vy += fy;
            }
            if (!p2.fixed) {
              p2.vx -= fx;
              p2.vy -= fy;
            }
          }
        }
      }

      // 2. Attraction along edges
      edges.forEach((edge) => {
        const p1 = currentPositions.get(edge.source);
        const p2 = currentPositions.get(edge.target);
        if (!p1 || !p2) return;

        const dx = p1.x - p2.x;
        const dy = p1.y - p2.y;
        const dist = Math.sqrt(dx * dx + dy * dy) || 1.0;
        const force = ((dist * dist) / k) * 0.08;
        const fx = (dx / dist) * force;
        const fy = (dy / dist) * force;

        if (!p1.fixed) {
          p1.vx -= fx;
          p1.vy -= fy;
        }
        if (!p2.fixed) {
          p2.vx += fx;
          p2.vy += fy;
        }
      });

      // 3. Weak gravity centering force
      nodes.forEach((node) => {
        const pos = currentPositions.get(node.id);
        if (!pos || pos.fixed) return;

        pos.vx += (cx - pos.x) * 0.02;
        pos.vy += (cy - pos.y) * 0.02;

        // Apply velocity with damping & bounds
        const speed = Math.sqrt(pos.vx * pos.vx + pos.vy * pos.vy) || 1.0;
        const maxStep = 25 * temp;
        const cappedSpeed = Math.min(speed, maxStep);

        pos.x += (pos.vx / speed) * cappedSpeed;
        pos.y += (pos.vy / speed) * cappedSpeed;

        pos.vx *= 0.5;
        pos.vy *= 0.5;

        // Keep inside canvas margins
        pos.x = Math.max(60, Math.min(width - 60, pos.x));
        pos.y = Math.max(60, Math.min(height - 60, pos.y));
      });
    }

    setTick((t) => t + 1);
  }, [nodes, edges, dimensions]);

  // Run layout simulation when nodes or dimensions change
  useEffect(() => {
    if (nodes.length > 0) {
      runLayoutSimulation();
    }
  }, [nodes, edges, runLayoutSimulation]);

  // Zoom and Pan Handlers
  const handleWheel = (e: React.WheelEvent) => {
    e.preventDefault();
    const zoomFactor = e.deltaY < 0 ? 1.1 : 0.9;
    setZoom((z) => Math.max(0.3, Math.min(2.8, z * zoomFactor)));
  };

  const handleMouseDown = (e: React.MouseEvent) => {
    if (e.button === 0 && !draggedNodeId) {
      setIsPanning(true);
      setStartPan({ x: e.clientX - pan.x, y: e.clientY - pan.y });
    }
  };

  const handleMouseMove = (e: React.MouseEvent) => {
    if (isPanning) {
      setPan({ x: e.clientX - startPan.x, y: e.clientY - startPan.y });
    } else if (draggedNodeId && containerRef.current) {
      const rect = containerRef.current.getBoundingClientRect();
      const mouseX = (e.clientX - rect.left - pan.x) / zoom;
      const mouseY = (e.clientY - rect.top - pan.y) / zoom;
      const pos = positionsRef.current.get(draggedNodeId);
      if (pos) {
        pos.x = mouseX;
        pos.y = mouseY;
        pos.fixed = true;
        setTick((t) => t + 1);
      }
    }
  };

  const handleMouseUp = () => {
    setIsPanning(false);
    if (draggedNodeId) {
      const pos = positionsRef.current.get(draggedNodeId);
      if (pos) pos.fixed = false;
      setDraggedNodeId(null);
    }
  };

  const resetView = () => {
    setZoom(1.0);
    setPan({ x: 0, y: 0 });
  };

  const fitToView = () => {
    if (nodes.length === 0) return;
    let minX = Infinity,
      minY = Infinity,
      maxX = -Infinity,
      maxY = -Infinity;

    nodes.forEach((n) => {
      const pos = positionsRef.current.get(n.id);
      if (pos) {
        minX = Math.min(minX, pos.x);
        maxX = Math.max(maxX, pos.x);
        minY = Math.min(minY, pos.y);
        maxY = Math.max(maxY, pos.y);
      }
    });

    const graphWidth = maxX - minX + 120;
    const graphHeight = maxY - minY + 120;
    const scaleX = dimensions.width / graphWidth;
    const scaleY = dimensions.height / graphHeight;
    const newZoom = Math.min(Math.min(scaleX, scaleY), 1.2);

    const midX = (minX + maxX) / 2;
    const midY = (minY + maxY) / 2;

    setZoom(Math.max(0.4, newZoom));
    setPan({
      x: dimensions.width / 2 - midX * newZoom,
      y: dimensions.height / 2 - midY * newZoom,
    });
  };

  // Node Icon & Palette Generator
  const getNodeStyling = (type: string, isSelected: boolean) => {
    const cleanType = type.toLowerCase();
    let border = "#38bdf8";
    let bg = "#0d1b2a";
    let text = "#e2e8f0";
    let icon = Globe;

    switch (cleanType) {
      case "incident":
        border = "#f43f5e";
        bg = "#2b1016";
        text = "#fecdd3";
        icon = ShieldAlert;
        break;
      case "domain":
        border = "#06b6d4";
        bg = "#08232c";
        text = "#cffafe";
        icon = Globe;
        break;
      case "url":
        border = "#38bdf8";
        bg = "#0b233a";
        text = "#e0f2fe";
        icon = LinkIcon;
        break;
      case "ipv4":
      case "ipv6":
        border = "#14b8a6";
        bg = "#082522";
        text = "#ccfbf1";
        icon = Server;
        break;
      case "email":
        border = "#818cf8";
        bg = "#151838";
        text = "#e0e7ff";
        icon = Mail;
        break;
      case "phone":
        border = "#10b981";
        bg = "#082618";
        text = "#d1fae5";
        icon = Phone;
        break;
      case "upi_id":
        border = "#a855f7";
        bg = "#25123d";
        text = "#f3e8ff";
        icon = CreditCard;
        break;
      case "crypto_address":
        border = "#f59e0b";
        bg = "#291c07";
        text = "#fef3c7";
        icon = Coins;
        break;
      case "organization_brand":
        border = "#f97316";
        bg = "#291508";
        text = "#ffedd5";
        icon = Building2;
        break;
    }

    if (isSelected) {
      border = "#38bdf8";
      bg = "#1e3a5f";
    }

    return { border, bg, text, icon };
  };

  return (
    <div
      ref={containerRef}
      className="relative w-full h-full min-h-[550px] bg-vyuh-canvas overflow-hidden select-none border border-vyuh-border-hairline rounded-sm"
      onWheel={handleWheel}
      onMouseDown={handleMouseDown}
      onMouseMove={handleMouseMove}
      onMouseUp={handleMouseUp}
    >
      {/* Background Dot Grid Matrix */}
      <svg className="absolute inset-0 w-full h-full pointer-events-none">
        <defs>
          <pattern
            id="vyuh-grid"
            width={32 * zoom}
            height={32 * zoom}
            patternUnits="userSpaceOnUse"
            patternTransform={`translate(${pan.x % (32 * zoom)}, ${pan.y % (32 * zoom)})`}
          >
            <circle cx="2" cy="2" r="1" fill="#1f2d42" opacity="0.6" />
          </pattern>
          {/* Edge Directional Arrows */}
          <marker
            id="edge-arrow"
            viewBox="0 0 10 10"
            refX="22"
            refY="5"
            markerWidth="6"
            markerHeight="6"
            orient="auto-start-reverse"
          >
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b" />
          </marker>
          <marker
            id="edge-arrow-selected"
            viewBox="0 0 10 10"
            refX="22"
            refY="5"
            markerWidth="7"
            markerHeight="7"
            orient="auto-start-reverse"
          >
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8" />
          </marker>
        </defs>
        <rect width="100%" height="100%" fill="url(#vyuh-grid)" />
      </svg>

      {/* Main Graph SVG Scene */}
      <svg className="absolute inset-0 w-full h-full">
        <g transform={`translate(${pan.x}, ${pan.y}) scale(${zoom})`}>
          {/* 1. Edges Layer */}
          {edges.map((edge) => {
            const p1 = positionsRef.current.get(edge.source);
            const p2 = positionsRef.current.get(edge.target);
            if (!p1 || !p2) return null;

            const isSelected = selectedEdgeId === edge.id;
            const isCoOccur = edge.relationship_type === "co_occurs_in_report";
            const strokeColor = isSelected
              ? "#38bdf8"
              : edge.is_dismissed
              ? "#ef4444"
              : isCoOccur
              ? "#475569"
              : "#64748b";

            const strokeWidth = isSelected ? 3 : isCoOccur ? 1.2 : 1.8;
            const strokeDash = isCoOccur ? "4,4" : undefined;

            // Midpoint coordinates for label
            const midX = (p1.x + p2.x) / 2;
            const midY = (p1.y + p2.y) / 2;

            return (
              <g
                key={edge.id}
                onClick={(e) => {
                  e.stopPropagation();
                  onSelectEdge(edge);
                }}
                style={{
                  opacity:
                    selectedNodeId &&
                    edge.source !== selectedNodeId &&
                    edge.target !== selectedNodeId
                      ? 0.22
                      : 1,
                }}
                className="cursor-pointer group transition-opacity"
              >
                <line
                  x1={p1.x}
                  y1={p1.y}
                  x2={p2.x}
                  y2={p2.y}
                  stroke={strokeColor}
                  strokeWidth={strokeWidth}
                  strokeDasharray={strokeDash}
                  markerEnd={isSelected ? "url(#edge-arrow-selected)" : "url(#edge-arrow)"}
                  className="transition-colors group-hover:stroke-sky-400"
                />

                {/* Edge Label Pill */}
                {showEdgeLabels && (
                  <g transform={`translate(${midX}, ${midY})`}>
                    <rect
                      x="-38"
                      y="-9"
                      width="76"
                      height="18"
                      rx="3"
                      fill="var(--vyuh-elevated)"
                      stroke={isSelected ? "var(--vyuh-accent)" : "var(--vyuh-border-hairline)"}
                      strokeWidth="1"
                    />
                    <text
                      x="0"
                      y="3"
                      textAnchor="middle"
                      fill={isSelected ? "var(--vyuh-accent)" : "var(--vyuh-text-secondary)"}
                      fontSize="9"
                      fontFamily="monospace"
                      fontWeight="bold"
                    >
                      {edge.relationship_type.replace(/_/g, " ").slice(0, 11)}
                    </text>
                  </g>
                )}
              </g>
            );
          })}

          {/* 2. Nodes Layer */}
          {nodes.map((node) => {
            const pos = positionsRef.current.get(node.id) || { x: 0, y: 0 };
            const isSelected = selectedNodeId === node.id;
            const isConnectedToSelected =
              !selectedNodeId ||
              isSelected ||
              edges.some(
                (e) =>
                  (e.source === selectedNodeId && e.target === node.id) ||
                  (e.target === selectedNodeId && e.source === node.id)
              );
            const { border, bg, icon: IconComponent } = getNodeStyling(
              node.entity_type,
              isSelected
            );

            // Radius scales slightly with connected degree
            const radius = 22 + Math.min(node.degree * 2, 14);

            return (
              <g
                key={node.id}
                transform={`translate(${pos.x}, ${pos.y})`}
                style={{ opacity: isConnectedToSelected ? 1 : 0.25 }}
                className="cursor-pointer transition-opacity"
                onClick={(e) => {
                  e.stopPropagation();
                  onSelectNode(node);
                }}
                onDoubleClick={(e) => {
                  e.stopPropagation();
                  if (onExpandNode) onExpandNode(node);
                }}
                onMouseDown={(e) => {
                  if (e.button === 0) {
                    e.stopPropagation();
                    setDraggedNodeId(node.id);
                  }
                }}
              >
                {/* Selection Pulse Halo */}
                {isSelected && (
                  <circle
                    cx="0"
                    cy="0"
                    r={radius + 8}
                    fill="none"
                    stroke="#38bdf8"
                    strokeWidth="2"
                    strokeDasharray="4,4"
                    className="animate-spin"
                    style={{ animationDuration: "12s" }}
                  />
                )}

                {/* Verification Badge Ring */}
                {node.verification_status === "analyst_verified" && (
                  <circle
                    cx="0"
                    cy="0"
                    r={radius + 3}
                    fill="none"
                    stroke="#22c55e"
                    strokeWidth="1.5"
                  />
                )}

                {/* Main Node Body */}
                <circle
                  cx="0"
                  cy="0"
                  r={radius}
                  fill={bg}
                  stroke={border}
                  strokeWidth={isSelected ? 2.5 : 1.5}
                  className="transition-transform hover:scale-110"
                />

                {/* Center Entity Icon */}
                <foreignObject
                  x={-12}
                  y={-12}
                  width="24"
                  height="24"
                  className="pointer-events-none"
                >
                  <div className="w-full h-full flex items-center justify-center">
                    <IconComponent className="h-4 w-4" style={{ color: border }} />
                  </div>
                </foreignObject>

                {/* Cross-Incident Badge (Report count > 1) */}
                {node.report_count > 1 && (
                  <g transform={`translate(${radius * 0.7}, ${-radius * 0.7})`}>
                    <circle cx="0" cy="0" r="8" fill="#f43f5e" stroke="#080c14" strokeWidth="1.5" />
                    <text
                      x="0"
                      y="3"
                      textAnchor="middle"
                      fill="#ffffff"
                      fontSize="9"
                      fontWeight="bold"
                    >
                      {node.report_count}
                    </text>
                  </g>
                )}

                {/* Label Underneath Node */}
                <text
                  x="0"
                  y={radius + 14}
                  textAnchor="middle"
                  fill={isSelected ? "var(--vyuh-accent)" : "var(--vyuh-text-primary)"}
                  fontSize="11"
                  fontFamily="system-ui, sans-serif"
                  fontWeight={isSelected ? "600" : "500"}
                  className="select-none"
                >
                  {node.safe_label.length > 20
                    ? `${node.safe_label.slice(0, 19)}…`
                    : node.safe_label}
                </text>

                {/* Type Subtitle */}
                <text
                  x="0"
                  y={radius + 26}
                  textAnchor="middle"
                  fill="#64748b"
                  fontSize="8"
                  fontFamily="monospace"
                  className="uppercase tracking-wider select-none"
                >
                  {node.entity_type}
                </text>
              </g>
            );
          })}
        </g>
      </svg>

      {/* Floating Canvas Controls Toolbar */}
      <div className="absolute bottom-4 left-4 z-10 flex items-center space-x-1.5 bg-vyuh-elevated border border-vyuh-border-hairline p-1.5 rounded-sm shadow-card text-vyuh-text-secondary">
        <button
          onClick={() => setZoom((z) => Math.min(2.8, z * 1.15))}
          className="p-1.5 hover:text-vyuh-text-primary hover:bg-vyuh-surface rounded-xs transition-colors"
          title="Zoom In (+)"
          aria-label="Zoom In"
        >
          <ZoomIn className="h-4 w-4" />
        </button>
        <button
          onClick={() => setZoom((z) => Math.max(0.3, z * 0.85))}
          className="p-1.5 hover:text-vyuh-text-primary hover:bg-vyuh-surface rounded-xs transition-colors"
          title="Zoom Out (-)"
          aria-label="Zoom Out"
        >
          <ZoomOut className="h-4 w-4" />
        </button>
        <div className="w-[1px] h-4 bg-vyuh-border-hairline" />
        <button
          onClick={fitToView}
          className="p-1.5 hover:text-vyuh-text-primary hover:bg-vyuh-surface rounded-xs transition-colors"
          title="Fit All Nodes in View"
          aria-label="Fit to View"
        >
          <Maximize2 className="h-4 w-4" />
        </button>
        <button
          onClick={resetView}
          className="p-1.5 hover:text-vyuh-text-primary hover:bg-vyuh-surface rounded-xs transition-colors"
          title="Reset Zoom & Pan"
          aria-label="Reset View"
        >
          <RotateCcw className="h-4 w-4" />
        </button>
        <div className="w-[1px] h-4 bg-vyuh-border-hairline" />
        <button
          onClick={runLayoutSimulation}
          className="p-1.5 hover:text-cyan-400 hover:bg-vyuh-surface rounded-xs transition-colors"
          title="Re-simulate Force Physics"
          aria-label="Re-simulate Force Physics"
        >
          <LayoutGrid className="h-4 w-4" aria-hidden="true" />
        </button>
        <button
          onClick={() => setShowEdgeLabels(!showEdgeLabels)}
          className={`p-1.5 rounded-xs transition-colors ${
            showEdgeLabels ? "text-cyan-400 bg-vyuh-surface" : "hover:text-vyuh-text-primary"
          }`}
          title="Toggle Edge Labels"
          aria-label="Toggle Edge Labels"
        >
          <Layers className="h-4 w-4" />
        </button>
        <span className="text-[10px] font-mono text-vyuh-text-muted px-1.5">
          {Math.round(zoom * 100)}%
        </span>
      </div>

      {/* Loading Overlay */}
      {isLoading && (
        <div className="absolute inset-0 bg-vyuh-canvas/85 flex items-center justify-center z-20">
          <div className="flex items-center space-x-3 bg-vyuh-surface border border-vyuh-border-hairline px-4 py-2.5 rounded-sm">
            <div className="w-4 h-4 border-2 border-cyan-400 border-t-transparent rounded-full animate-spin" />
            <span className="text-xs font-mono text-cyan-400 uppercase tracking-wider">
              Traversing ThreatGraph Neighborhood…
            </span>
          </div>
        </div>
      )}

      {/* Empty Graph Banner */}
      {!isLoading && nodes.length === 0 && (
        <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none p-6 text-center">
          <ShieldAlert className="h-10 w-10 text-vyuh-text-muted mb-3 opacity-60" />
          <h3 className="text-sm font-semibold text-vyuh-text-primary mb-1">
            No Correlated Observables in View
          </h3>
          <p className="text-xs text-vyuh-text-secondary max-w-sm">
            Try adjusting your query, lowering depth filters, or reconciling incident reports to discover entity relationships.
          </p>
        </div>
      )}
    </div>
  );
}

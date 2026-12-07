"use client";

import React, { useEffect, useRef, useState } from "react";
import { CampaignGraphResponse } from "@/types/campaign";
import { RefreshCw, ZoomIn, ZoomOut } from "lucide-react";

interface CampaignMiniGraphProps {
  graphData: CampaignGraphResponse;
}

export function CampaignMiniGraph({ graphData }: CampaignMiniGraphProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [nodes, setNodes] = useState<any[]>([]);
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });
  const [hoveredNode, setHoveredNode] = useState<any | null>(null);

  // Initialize and run simple circular / force layout
  useEffect(() => {
    if (!graphData.nodes || graphData.nodes.length === 0) return;

    const width = 600;
    const height = 400;
    const centerX = width / 2;
    const centerY = height / 2;

    const positioned = graphData.nodes.map((node, idx) => {
      if (node.entity_type === "campaign") {
        return { ...node, x: centerX, y: centerY };
      }
      // Circular distribution around central campaign node
      const angle = (idx / (graphData.nodes.length - 1)) * 2 * Math.PI;
      const radius = node.entity_type === "incident" ? 130 : 180;
      return {
        ...node,
        x: centerX + radius * Math.cos(angle),
        y: centerY + radius * Math.sin(angle),
      };
    });

    setNodes(positioned);
    setZoom(1);
    setPan({ x: 0, y: 0 });
  }, [graphData]);

  // Pan handlers
  const handleMouseDown = (e: React.MouseEvent) => {
    if (e.target !== containerRef.current && (e.target as HTMLElement).tagName !== "svg") return;
    setIsDragging(true);
    setDragStart({ x: e.clientX - pan.x, y: e.clientY - pan.y });
  };

  const handleMouseMove = (e: React.MouseEvent) => {
    if (!isDragging) return;
    setPan({ x: e.clientX - dragStart.x, y: e.clientY - dragStart.y });
  };

  const handleMouseUp = () => setIsDragging(false);

  const getNodeColor = (node: any) => {
    if (node.entity_type === "campaign") return "#06b6d4"; // Cyan
    if (node.entity_type === "incident") return "#e11d48"; // Rose
    if (node.is_primary_pivot) return "#f59e0b"; // Amber (Primary Pivot)
    return "#3b82f6"; // Blue
  };

  return (
    <div
      ref={containerRef}
      onMouseDown={handleMouseDown}
      onMouseMove={handleMouseMove}
      onMouseUp={handleMouseUp}
      className="relative w-full h-[400px] bg-[#070B12] border border-vyuh-border-hairline rounded-xs overflow-hidden select-none cursor-grab active:cursor-grabbing"
    >
      {/* Controls */}
      <div className="absolute top-2 right-2 z-10 flex items-center space-x-1 bg-vyuh-elevated/90 border border-vyuh-border-hairline rounded-xs p-1">
        <button
          onClick={() => setZoom((z) => Math.min(2.5, z + 0.2))}
          className="p-1 hover:bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary rounded-xs"
          title="Zoom In"
        >
          <ZoomIn className="h-3.5 w-3.5" />
        </button>
        <button
          onClick={() => setZoom((z) => Math.max(0.4, z - 0.2))}
          className="p-1 hover:bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary rounded-xs"
          title="Zoom Out"
        >
          <ZoomOut className="h-3.5 w-3.5" />
        </button>
        <button
          onClick={() => {
            setZoom(1);
            setPan({ x: 0, y: 0 });
          }}
          className="p-1 hover:bg-vyuh-surface text-vyuh-text-secondary hover:text-vyuh-text-primary rounded-xs"
          title="Reset View"
        >
          <RefreshCw className="h-3.5 w-3.5" />
        </button>
      </div>

      {/* SVG Canvas */}
      <svg className="w-full h-full" viewBox="0 0 600 400">
        <defs>
          <marker
            id="campaign-arrow"
            viewBox="0 0 10 10"
            refX="22"
            refY="5"
            markerWidth="5"
            markerHeight="5"
            orient="auto"
          >
            <path d="M 0 1 L 9 5 L 0 9 z" fill="#1e293b" />
          </marker>
        </defs>

        <g transform={`translate(${pan.x}, ${pan.y}) scale(${zoom})`}>
          {/* Edges */}
          {graphData.edges.map((edge) => {
            const sourceNode = nodes.find((n) => n.id === edge.source);
            const targetNode = nodes.find((n) => n.id === edge.target);
            if (!sourceNode || !targetNode) return null;

            return (
              <g key={edge.id}>
                <line
                  x1={sourceNode.x}
                  y1={sourceNode.y}
                  x2={targetNode.x}
                  y2={targetNode.y}
                  stroke="#1e293b"
                  strokeWidth="1.5"
                  strokeDasharray={edge.relationship_type === "includes_incident" ? "3,3" : undefined}
                />
              </g>
            );
          })}

          {/* Nodes */}
          {nodes.map((node) => {
            const color = getNodeColor(node);
            const isHovered = hoveredNode?.id === node.id;
            const radius = node.entity_type === "campaign" ? 22 : node.is_primary_pivot ? 16 : 13;

            return (
              <g
                key={node.id}
                transform={`translate(${node.x}, ${node.y})`}
                onMouseEnter={() => setHoveredNode(node)}
                onMouseLeave={() => setHoveredNode(null)}
                className="cursor-pointer transition-transform"
              >
                {/* Halo */}
                {isHovered && (
                  <circle
                    r={radius + 6}
                    fill={color}
                    fillOpacity="0.25"
                    stroke={color}
                    strokeWidth="1"
                  />
                )}

                <circle
                  r={radius}
                  fill="#0d1525"
                  stroke={color}
                  strokeWidth={node.is_primary_pivot ? "2.5" : "1.5"}
                />

                {/* Node Label / Icon Indicator */}
                <text
                  textAnchor="middle"
                  dy=".3em"
                  fontSize={node.entity_type === "campaign" ? "9" : "8"}
                  fontFamily="monospace"
                  fill="#f1f5f9"
                  fontWeight="bold"
                >
                  {node.entity_type === "campaign"
                    ? "CMP"
                    : node.entity_type === "incident"
                    ? "INC"
                    : node.entity_type.slice(0, 3).toUpperCase()}
                </text>

                {/* Label text beneath node */}
                <text
                  textAnchor="middle"
                  y={radius + 12}
                  fontSize="8"
                  fontFamily="monospace"
                  fill="#94a3b8"
                  className="pointer-events-none"
                >
                  {node.safe_label.length > 20
                    ? `${node.safe_label.slice(0, 18)}...`
                    : node.safe_label}
                </text>
              </g>
            );
          })}
        </g>
      </svg>

      {/* Hover Tooltip */}
      {hoveredNode && (
        <div className="absolute bottom-3 left-3 pointer-events-none p-2 bg-vyuh-elevated/95 border border-vyuh-border-hairline rounded-xs text-[11px] font-mono text-vyuh-text-primary shadow-card max-w-xs space-y-0.5">
          <div className="flex items-center space-x-1.5">
            <span
              className="w-2 h-2 rounded-full"
              style={{ backgroundColor: getNodeColor(hoveredNode) }}
            />
            <span className="font-semibold">{hoveredNode.entity_reference}</span>
            <span className="text-vyuh-text-muted">({hoveredNode.entity_type})</span>
          </div>
          <div className="text-vyuh-text-secondary truncate">{hoveredNode.safe_label}</div>
          {hoveredNode.is_primary_pivot && (
            <span className="inline-block text-[9px] px-1 py-0.2 bg-amber-950 text-amber-300 border border-amber-800 rounded-xs">
              Primary Pivot Indicator
            </span>
          )}
        </div>
      )}
    </div>
  );
}

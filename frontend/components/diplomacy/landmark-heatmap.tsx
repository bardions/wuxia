"use client";

import React, { useState } from "react";
import {
  Compass,
  Crown,
  Flame,
  Info,
  Landmark,
  MapPin,
  Mountain,
  Shield,
  ShieldAlert,
  Sparkles,
  Swords,
  TrendingUp,
} from "lucide-react";
import type { RegionalLandmarkInfluence } from "@/lib/types";

interface LandmarkMapProps {
  landmarks: RegionalLandmarkInfluence[];
  selectedLandmarkId?: string | null;
  onSelectLandmark?: (landmark: RegionalLandmarkInfluence) => void;
  sectName?: string;
}

interface MapCoordinate {
  x: number;
  y: number;
  regionLabel: string;
}

// Fixed geospatial anchors across the realm provincial canvas (viewBox 0 0 800 500)
const LANDMARK_POSITIONS: Record<string, MapCoordinate> = {
  "Mount Hua Precipice": { x: 260, y: 140, regionLabel: "Northern Peaks" },
  "Dragon Vein Springs": { x: 420, y: 240, regionLabel: "Central Valley" },
  "Ancient Sword Grotto": { x: 180, y: 280, regionLabel: "Western Highlands" },
  "Cloud Mist Valley": { x: 340, y: 380, regionLabel: "Southern Mist" },
  "Thousand Bamboo Grove": { x: 620, y: 220, regionLabel: "Eastern Reach" },
  "Phoenix Caldera": { x: 540, y: 380, regionLabel: "Southern Basin" },
  "Black Tortoise Citadel": { x: 500, y: 110, regionLabel: "Northern Tundra" },
};

function getCoordinateForLandmark(landmark: RegionalLandmarkInfluence, index: number): MapCoordinate {
  if (LANDMARK_POSITIONS[landmark.landmark_name]) {
    return LANDMARK_POSITIONS[landmark.landmark_name];
  }
  // Deterministic fallback based on landmark_id / index
  const positions = [
    { x: 220, y: 160, regionLabel: "Highlands" },
    { x: 400, y: 220, regionLabel: "Central River" },
    { x: 580, y: 180, regionLabel: "Eastern Border" },
    { x: 300, y: 340, regionLabel: "Misty Vale" },
    { x: 520, y: 340, regionLabel: "Southern Wilds" },
    { x: 420, y: 120, regionLabel: "Cloud Gate" },
  ];
  return positions[index % positions.length];
}

export function LandmarkHeatmap({
  landmarks,
  selectedLandmarkId,
  onSelectLandmark,
  sectName,
}: LandmarkMapProps) {
  const [hoveredLandmark, setHoveredLandmark] = useState<RegionalLandmarkInfluence | null>(null);
  const [activeRegionFilter, setActiveRegionFilter] = useState<string>("all");

  const activeLandmark =
    hoveredLandmark ||
    landmarks.find((l) => l.landmark_id === selectedLandmarkId) ||
    null;

  // Calculate realm-wide player control vs rivals
  let playerTotalShare = 0;
  let totalLandmarksCount = landmarks.length;
  let dominantLandmarksCount = 0;

  landmarks.forEach((l) => {
    const playerShare = l.sect_influence_shares.find((s) => s.is_player || s.sect_name === sectName);
    if (playerShare) {
      playerTotalShare += playerShare.share_percentage;
    }
    if (l.dominant_sect_name === sectName || (l.dominant_sect_name && l.status === "dominant")) {
      dominantLandmarksCount += 1;
    }
  });

  const averagePlayerInfluence = totalLandmarksCount > 0 ? Math.round(playerTotalShare / totalLandmarksCount) : 0;

  const filteredLandmarks = landmarks.filter((l) => {
    if (activeRegionFilter === "all") return true;
    return l.region_name === activeRegionFilter;
  });

  const regions = Array.from(new Set(landmarks.map((l) => l.region_name).filter(Boolean)));

  return (
    <div className="space-y-6">
      {/* Overview Statistics Banner */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3.5">
          <div className="flex items-center gap-2 text-[var(--gold)] mb-1">
            <Landmark className="h-4 w-4" />
            <span className="text-[10px] font-mono font-bold uppercase tracking-wider">Provincial Sites</span>
          </div>
          <p className="font-mono text-xl font-bold text-[var(--text-primary)]">{landmarks.length}</p>
        </div>

        <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3.5">
          <div className="flex items-center gap-2 text-[var(--jade)] mb-1">
            <TrendingUp className="h-4 w-4" />
            <span className="text-[10px] font-mono font-bold uppercase tracking-wider">Avg Sect Influence</span>
          </div>
          <p className="font-mono text-xl font-bold text-[var(--jade)]">{averagePlayerInfluence}%</p>
        </div>

        <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3.5">
          <div className="flex items-center gap-2 text-[var(--gold)] mb-1">
            <Crown className="h-4 w-4" />
            <span className="text-[10px] font-mono font-bold uppercase tracking-wider">Contested Realms</span>
          </div>
          <p className="font-mono text-xl font-bold text-[var(--gold)]">
            {landmarks.filter((l) => l.status === "contested").length}
          </p>
        </div>

        <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3.5">
          <div className="flex items-center gap-2 text-[var(--cinnabar)] mb-1">
            <ShieldAlert className="h-4 w-4" />
            <span className="text-[10px] font-mono font-bold uppercase tracking-wider">Unclaimed Grottos</span>
          </div>
          <p className="font-mono text-xl font-bold text-[var(--text-muted)]">
            {landmarks.filter((l) => l.status === "unclaimed").length}
          </p>
        </div>
      </div>

      {/* Region Filter Bar */}
      <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3">
        <span className="text-xs font-mono font-bold uppercase tracking-wider text-[var(--text-muted)] flex items-center gap-1.5">
          <Compass className="h-3.5 w-3.5 text-[var(--gold)]" />
          <span>Provincial Hegemony Radar</span>
        </span>

        <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar">
          <button
            type="button"
            onClick={() => setActiveRegionFilter("all")}
            className={`rounded-full border px-3 py-1 text-xs transition-all ${
              activeRegionFilter === "all"
                ? "border-[var(--gold)] bg-[rgba(217,160,91,0.2)] text-[var(--gold)] font-medium"
                : "border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"
            }`}
          >
            All Territories
          </button>
          {regions.map((reg) => (
            <button
              type="button"
              key={reg}
              onClick={() => setActiveRegionFilter(reg)}
              className={`rounded-full border px-3 py-1 text-xs transition-all ${
                activeRegionFilter === reg
                  ? "border-[var(--jade)] bg-[rgba(118,170,152,0.2)] text-[var(--jade)] font-medium"
                  : "border-[var(--border-subtle)] text-[var(--text-secondary)] hover:border-[var(--border-strong)]"
              }`}
            >
              {reg}
            </button>
          ))}
        </div>
      </div>

      {/* Interactive SVG Map & Detail Inspector */}
      <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
        {/* SVG Heatmap Canvas */}
        <div className="ink-surface relative overflow-hidden rounded-2xl border border-[var(--border-strong)] bg-[radial-gradient(ellipse_at_center,_var(--tw-gradient-stops))] from-[var(--ink-panel-surface-raised)] via-[var(--ink-panel-surface)] to-[var(--ink-panel-background)] p-4 shadow-xl">
          {/* Map Title Overlay */}
          <div className="absolute top-4 left-4 z-10 pointer-events-none">
            <span className="font-serif text-xs font-bold uppercase tracking-widest text-[var(--gold)]">
              The Grand Provincial Atlas
            </span>
            <p className="text-[10px] text-[var(--text-muted)] font-mono">
              Hover nodes to inspect regional influence gradient
            </p>
          </div>

          <svg
            viewBox="0 0 800 500"
            className="w-full h-auto min-h-[380px] max-h-[520px] select-none"
            aria-label="Interactive Hegemony Map"
          >
            <defs>
              {/* Regional Grid Pattern */}
              <pattern id="map-grid" width="40" height="40" patternUnits="userSpaceOnUse">
                <path d="M 40 0 L 0 0 0 40" fill="none" stroke="color-mix(in srgb, var(--gold) 4%, transparent)" strokeWidth="1" />
              </pattern>

              {/* Player Gradient Aura */}
              <radialGradient id="player-heat-glow" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stopColor="var(--jade)" stopOpacity="0.6" />
                <stop offset="50%" stopColor="var(--jade)" stopOpacity="0.2" />
                <stop offset="100%" stopColor="var(--jade)" stopOpacity="0" />
              </radialGradient>

              {/* Rival Dominant Gradient Aura */}
              <radialGradient id="rival-heat-glow" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stopColor="var(--gold)" stopOpacity="0.5" />
                <stop offset="60%" stopColor="var(--gold)" stopOpacity="0.15" />
                <stop offset="100%" stopColor="var(--gold)" stopOpacity="0" />
              </radialGradient>

              {/* Contested Gradient Aura */}
              <radialGradient id="contested-heat-glow" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stopColor="var(--cinnabar)" stopOpacity="0.5" />
                <stop offset="60%" stopColor="var(--cinnabar)" stopOpacity="0.15" />
                <stop offset="100%" stopColor="var(--cinnabar)" stopOpacity="0" />
              </radialGradient>
            </defs>

            {/* Background Grid */}
            <rect width="800" height="500" fill="url(#map-grid)" />

            {/* Stylized Mountainous Topography Curves */}
            <g opacity="0.25" stroke="var(--border-subtle)" fill="none" strokeWidth="1.5">
              {/* Northern Ridge */}
              <path d="M 50 180 Q 200 90, 400 120 T 750 100" />
              <path d="M 100 140 Q 250 80, 450 100 T 700 80" />
              {/* Central Mountain Backbone */}
              <path d="M 80 300 Q 300 240, 500 270 T 720 230" />
              {/* Southern River Valley */}
              <path d="M 120 420 Q 350 360, 550 410 T 760 360" />
              {/* Connecting Provincial Leyline Roads */}
              <path
                d="M 260 140 L 420 240 L 620 220 L 540 380 L 340 380 L 180 280 Z"
                stroke="color-mix(in srgb, var(--gold) 12%, transparent)"
                strokeDasharray="4,4"
              />
            </g>

            {/* Landmark Aura Glows & Heatmap Circles */}
            {filteredLandmarks.map((landmark, idx) => {
              const pos = getCoordinateForLandmark(landmark, idx);
              const isSelected = activeLandmark?.landmark_id === landmark.landmark_id;
              const isPlayerDominant = landmark.dominant_sect_name === sectName;
              const isContested = landmark.status === "contested";

              const auraGradient = isPlayerDominant
                ? "url(#player-heat-glow)"
                : isContested
                ? "url(#contested-heat-glow)"
                : "url(#rival-heat-glow)";

              // Radius scaled by prestige gravity (10-50)
              const heatRadius = Math.max(35, Math.min(85, (landmark.prestige_gravity || 20) * 2.2));

              return (
                <g key={`aura-${landmark.landmark_id}`}>
                  {/* Heatmap Influence Halo */}
                  <circle
                    cx={pos.x}
                    cy={pos.y}
                    r={heatRadius}
                    fill={auraGradient}
                    className="transition-all duration-300"
                  />

                  {/* Pulsing Concentric Influence Ring */}
                  <circle
                    cx={pos.x}
                    cy={pos.y}
                    r={isSelected ? 26 : 18}
                    fill="none"
                    stroke={
                      isPlayerDominant
                        ? "var(--jade)"
                        : isContested
                        ? "var(--cinnabar)"
                        : "var(--gold)"
                    }
                    strokeWidth={isSelected ? "2.5" : "1.5"}
                    strokeDasharray={isContested ? "3,3" : "none"}
                    className="transition-all duration-200"
                  />
                </g>
              );
            })}

            {/* Landmark Interactive Nodes & Labels */}
            {filteredLandmarks.map((landmark, idx) => {
              const pos = getCoordinateForLandmark(landmark, idx);
              const isSelected = activeLandmark?.landmark_id === landmark.landmark_id;
              const isPlayerDominant = landmark.dominant_sect_name === sectName;

              return (
                <g
                  key={landmark.landmark_id}
                  className="cursor-pointer group"
                  onMouseEnter={() => setHoveredLandmark(landmark)}
                  onMouseLeave={() => setHoveredLandmark(null)}
                  onClick={() => onSelectLandmark?.(landmark)}
                >
                  {/* Core Node Marker */}
                  <circle
                    cx={pos.x}
                    cy={pos.y}
                    r={isSelected ? 10 : 8}
                    fill={isPlayerDominant ? "var(--jade-deep)" : "var(--surface-raised)"}
                    stroke={isPlayerDominant ? "var(--jade)" : "var(--gold)"}
                    strokeWidth="2"
                    className="transition-transform group-hover:scale-125"
                  />

                  {/* Inner Status Dot */}
                  <circle
                    cx={pos.x}
                    cy={pos.y}
                    r="3.5"
                    fill={
                      isPlayerDominant
                        ? "var(--jade)"
                        : landmark.status === "contested"
                        ? "var(--cinnabar)"
                        : "var(--gold)"
                    }
                  />

                  {/* Landmark Text Label */}
                  <text
                    x={pos.x}
                    y={pos.y + 24}
                    textAnchor="middle"
                    className={`font-serif text-[11px] font-bold tracking-tight select-none transition-colors ${
                      isSelected
                        ? "fill-[var(--gold)] font-extrabold"
                        : "fill-[var(--text-primary)] group-hover:fill-[var(--jade)]"
                    }`}
                  >
                    {landmark.landmark_name}
                  </text>

                  {/* Region Subtitle */}
                  <text
                    x={pos.x}
                    y={pos.y + 36}
                    textAnchor="middle"
                    className="font-mono text-[9px] fill-[var(--text-muted)] select-none uppercase tracking-wider"
                  >
                    {landmark.region_name || pos.regionLabel}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>

        {/* Selected Landmark Inspector Side Panel */}
        <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--surface)] p-5 space-y-4 shadow-sm flex flex-col justify-between">
          {activeLandmark ? (
            <div className="space-y-4">
              <div className="border-b border-[var(--border-subtle)] pb-3">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono uppercase font-bold text-[var(--gold)]">
                    {activeLandmark.region_name}
                  </span>
                  <span
                    className={`rounded-full border px-2 py-0.5 text-[9px] font-mono font-bold uppercase ${
                      activeLandmark.status === "dominant"
                        ? "border-[var(--jade)] text-[var(--jade)] bg-[rgba(118,170,152,0.1)]"
                        : activeLandmark.status === "contested"
                        ? "border-[var(--cinnabar)] text-[var(--cinnabar)] bg-[rgba(194,59,34,0.1)]"
                        : "border-[var(--border-subtle)] text-[var(--text-muted)] bg-[var(--surface-raised)]"
                    }`}
                  >
                    {activeLandmark.status}
                  </span>
                </div>

                <h4 className="mt-1 font-serif text-lg font-bold text-[var(--text-primary)]">
                  {activeLandmark.landmark_name}
                </h4>
                <p className="text-xs text-[var(--text-muted)] mt-0.5 font-mono">
                  Affinity: <span className="text-[var(--gold)] uppercase">{activeLandmark.dominant_affinity}</span>
                </p>
              </div>

              {/* Dominant Sect & Strategic Yield */}
              <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-raised)] p-3 space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-[var(--text-muted)]">Ruler:</span>
                  <span className="font-semibold text-[var(--text-primary)]">
                    {activeLandmark.dominant_sect_name || "No Dominant Sect"}
                  </span>
                </div>
                <div className="flex items-center justify-between text-xs">
                  <span className="text-[var(--text-muted)]">Prestige Gravity:</span>
                  <span className="font-mono font-bold text-[var(--gold)]">
                    +{activeLandmark.prestige_gravity} / season
                  </span>
                </div>
              </div>

              {/* Hegemony Breakdown Bar */}
              <div className="space-y-2">
                <span className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[var(--text-muted)] block">
                  Sect Hegemony Breakdown
                </span>

                <div className="space-y-2">
                  {activeLandmark.sect_influence_shares.map((share, i) => (
                    <div key={i} className="space-y-1">
                      <div className="flex items-center justify-between text-xs">
                        <span
                          className={`font-medium ${
                            share.is_player || share.sect_name === sectName
                              ? "text-[var(--jade)] font-bold"
                              : "text-[var(--text-secondary)]"
                          }`}
                        >
                          {share.sect_name} {share.is_player && "(You)"}
                        </span>
                        <span className="font-mono text-xs font-bold text-[var(--text-primary)]">
                          {share.share_percentage}%
                        </span>
                      </div>
                      <div className="h-1.5 w-full rounded-full bg-[var(--surface-selected)] overflow-hidden">
                        <div
                          className={`h-full rounded-full transition-all duration-500 ${
                            share.is_player || share.sect_name === sectName
                              ? "bg-[var(--jade)]"
                              : "bg-[var(--gold)]"
                          }`}
                          style={{ width: `${Math.min(100, Math.max(0, share.share_percentage))}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-3 py-8 text-center text-xs text-[var(--text-muted)]">
              <MapPin className="mx-auto h-6 w-6 text-[var(--gold)]" />
              <p className="font-serif text-sm font-bold text-[var(--text-primary)]">
                Select a Provincial Landmark
              </p>
              <p className="text-[11px] leading-relaxed">
                Click any node on the provincial atlas to review hegemony shares, prestige yields, and garrison influence.
              </p>
            </div>
          )}

          <div className="pt-3 border-t border-[var(--border-subtle)] text-[10px] text-[var(--text-muted)] font-mono flex items-center gap-1.5">
            <Info className="h-3 w-3 text-[var(--gold)] shrink-0" />
            <span>Influence updates every 90-day seasonal reckoning cycle.</span>
          </div>
        </div>
      </div>
    </div>
  );
}
